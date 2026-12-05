"""Trained classifier module.

Two backends share one interface:

* ``charngram`` (default): a linear model over hashed character and word n-grams,
  trained by the evaluation harness on Arabic and English data. Serving needs only
  numpy, so it runs anywhere the server runs.
* ``hf``: an open-weight pretrained transformer detector loaded from a local
  directory. Used only if its license was verified (eval/verify_license.py) and it
  beats the baseline on held-out data. Requires the optional ``transformers`` extra.

No generative LLM is used, and no text leaves the server.
"""

from __future__ import annotations

import math
import zlib
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import numpy as np

from app.engine import text as T

MODELS = Path(__file__).parent / "models"
DIM = 1 << 18


class Classifier(Protocol):
    name: str

    def predict(self, texts: list[str]) -> list[float]: ...


def _hash(token: str) -> int:
    return zlib.crc32(token.encode("utf-8")) & (DIM - 1)


def featurize(text: str) -> dict[int, float]:
    """Sparse log-scaled, L2-normalized hashed n-gram counts."""
    clean = T.strip_for_analysis(text).lower()
    counts: dict[int, float] = {}
    padded = f" {' '.join(clean.split())} "
    for n in (2, 3, 4):
        for i in range(len(padded) - n + 1):
            h = _hash(f"c{n}:{padded[i : i + n]}")
            counts[h] = counts.get(h, 0.0) + 1.0
    toks = T.words(clean)
    for i, tok in enumerate(toks):
        h = _hash(f"w1:{tok}")
        counts[h] = counts.get(h, 0.0) + 1.0
        if i + 1 < len(toks):
            h = _hash(f"w2:{tok} {toks[i + 1]}")
            counts[h] = counts.get(h, 0.0) + 1.0
    for k, v in counts.items():
        counts[k] = 1.0 + math.log(v)
    norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
    return {k: v / norm for k, v in counts.items()}


class CharNgramClassifier:
    name = "charngram"

    def __init__(self, weights: np.ndarray, bias: float, version: str):
        self.weights = weights
        self.bias = bias
        self.version = version

    @classmethod
    def load(cls, path: Path) -> CharNgramClassifier:
        data = np.load(path, allow_pickle=False)
        return cls(data["weights"].astype(np.float32), float(data["bias"]), str(data["version"]))

    def predict(self, texts: list[str]) -> list[float]:
        out = []
        for t in texts:
            feats = featurize(t)
            idx = np.fromiter(feats.keys(), dtype=np.int64, count=len(feats))
            val = np.fromiter(feats.values(), dtype=np.float32, count=len(feats))
            z = float(self.weights[idx] @ val) + self.bias
            out.append(1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z)))))
        return out


class HFClassifier:  # pragma: no cover - exercised in the eval workflow
    name = "hf"

    def __init__(self, model_dir: str, ai_label: str | None = None):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).eval()
        labels = {v.lower(): int(k) for k, v in self.model.config.id2label.items()}
        if ai_label is not None:
            self.ai_index = labels[ai_label.lower()]
        else:
            guess = [
                i
                for name, i in labels.items()
                if name in {"fake", "ai", "machine", "label_1", "generated"}
            ]
            self.ai_index = guess[0] if guess else 1

    def predict(self, texts: list[str]) -> list[float]:
        import torch

        out = []
        with torch.no_grad():
            for t in texts:
                enc = self.tok(t, truncation=True, max_length=512, return_tensors="pt")
                probs = torch.softmax(self.model(**enc).logits, dim=-1)[0]
                out.append(float(probs[self.ai_index]))
        return out


@lru_cache(maxsize=1)
def default_classifier() -> Classifier | None:
    path = MODELS / "charngram_v1.npz"
    if path.exists():
        return CharNgramClassifier.load(path)
    return None
