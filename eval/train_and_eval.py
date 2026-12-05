"""Phase 1 training and evaluation harness.

Reads eval/data/*.jsonl, builds frequency tables, fits the statistical model and the
char n-gram classifier on a topic-disjoint train split, evaluates every engine and the
fused score on a held-out test split, and writes:

  server/app/engine/models/{freq_ar,freq_en}.json.gz, stats_v1.json, charngram_v1.npz
  eval/reports/phase1_metrics.json, eval/reports/phase1.md

Metrics are reported per language and per dialect, including failures.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

from app.core.config import Settings  # noqa: E402
from app.core.scoring import EngineScores, fuse, label_for  # noqa: E402
from app.engine import classifier as C  # noqa: E402
from app.engine import statistics as S  # noqa: E402
from app.engine import structure as R  # noqa: E402
from app.engine import text as T  # noqa: E402
from app.engine.analyze import analyze  # noqa: E402

MODELS = ROOT / "server" / "app" / "engine" / "models"
DATA = ROOT / "eval" / "data"
REPORTS = ROOT / "eval" / "reports"


def load(pattern: str) -> list[dict]:
    rows = []
    for path in sorted(DATA.glob(pattern)):
        rows += [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]
    return rows


def split_of(row: dict) -> str:
    h = int(hashlib.md5(row["topic"].encode("utf-8")).hexdigest(), 16) % 100
    return "train" if h < 60 else "val" if h < 80 else "test"


def build_frequency_tables(rows: list[dict]) -> dict[str, int]:
    sizes = {}
    for lang in ("ar", "en"):
        counts: Counter[str] = Counter()
        for r in rows:
            if r["language"] == lang:
                counts.update(w.lower() for w in T.words(T.strip_for_analysis(r["text"])))
        total = sum(counts.values())
        if not total:
            continue
        table = {w: round(math.log10(c / total), 3) for w, c in counts.most_common(40000)}
        with gzip.open(MODELS / f"freq_{lang}.json.gz", "wt", encoding="utf-8") as fh:
            json.dump(table, fh, ensure_ascii=False)
        sizes[lang] = len(table)
    S.frequency_table.cache_clear()
    return sizes


def group(r: dict) -> str:
    if r["language"] == "ar":
        return f"ar-{r.get('dialect') or 'msa'}"
    return "en"


def short_gen(r: dict) -> str:
    return (r.get("generator") or "").split("/")[-1]


def fit_stats(train: list[dict]) -> dict:
    params = {"version": "stats-v1", "languages": {}}
    for lang in ("ar", "en"):
        rows = [r for r in train if r["language"] == lang]
        X = np.array([[r["_stat"][f] for f in S.FEATURES] for r in rows])
        y = np.array([r["label"] == "ai" for r in rows], dtype=int)
        mean, scale = X.mean(axis=0), X.std(axis=0)
        scale[scale == 0] = 1.0
        lr = LogisticRegression(C=0.5, max_iter=2000, class_weight="balanced").fit((X - mean) / scale, y)
        params["languages"][lang] = {
            "mean": dict(zip(S.FEATURES, mean.round(6).tolist(), strict=True)),
            "scale": dict(zip(S.FEATURES, scale.round(6).tolist(), strict=True)),
            "coef": dict(zip(S.FEATURES, lr.coef_[0].round(6).tolist(), strict=True)),
            "intercept": round(float(lr.intercept_[0]), 6),
            "n_train": int(len(rows)),
        }
    (MODELS / "stats_v1.json").write_text(json.dumps(params, indent=1), encoding="utf-8")
    S.model.cache_clear()
    return params


def hashed_matrix(texts: list[str]) -> csr_matrix:
    data, idx, ptr = [], [], [0]
    for t in texts:
        f = C.featurize(t)
        idx.extend(f.keys())
        data.extend(f.values())
        ptr.append(len(idx))
    return csr_matrix((np.array(data, np.float32), np.array(idx), np.array(ptr)), shape=(len(texts), C.DIM))


def fit_charngram(train: list[dict], val: list[dict]) -> tuple[C.CharNgramClassifier, dict]:
    Xtr = hashed_matrix([r["text"] for r in train])
    ytr = np.array([r["label"] == "ai" for r in train], dtype=int)
    Xva = hashed_matrix([r["text"] for r in val])
    yva = np.array([r["label"] == "ai" for r in val], dtype=int)
    best, best_auc, tried = None, -1.0, {}
    for c in (0.5, 2.0, 8.0, 32.0):
        lr = LogisticRegression(C=c, max_iter=3000, class_weight="balanced").fit(Xtr, ytr)
        auc = roc_auc_score(yva, lr.decision_function(Xva))
        tried[str(c)] = round(float(auc), 4)
        if auc > best_auc:
            best, best_auc = lr, auc
    w = best.coef_[0].astype(np.float32)
    np.savez_compressed(MODELS / "charngram_v1.npz", weights=w, bias=np.float32(best.intercept_[0]),
                        version=np.array("charngram-v1"))
    C.default_classifier.cache_clear()
    return C.CharNgramClassifier.load(MODELS / "charngram_v1.npz"), {"val_auc_by_C": tried}


def metrics(rows: list[dict], key: str, settings: Settings) -> dict:
    """Positive class = AI. Inconclusive cases are excluded from precision/recall/FPR
    and reported as their own share."""
    out = {}
    groups = defaultdict(list)
    for r in rows:
        groups["all"].append(r)
        groups[r["language"]].append(r)
        groups[group(r)].append(r)
        groups[f"{r['language']}/genre:{r.get('genre') or 'wiki'}"].append(r)
        if r["label"] == "ai":
            groups[f"gen:{short_gen(r)}"].append(r)
    for g, rs in sorted(groups.items()):
        y = [r["label"] == "ai" for r in rs]
        s = [r[key] for r in rs]
        labels = [label_for(v, settings).value for v in s]
        tp = sum(1 for yi, li in zip(y, labels, strict=True) if yi and li == "likely_ai")
        fp = sum(1 for yi, li in zip(y, labels, strict=True) if not yi and li == "likely_ai")
        fn = sum(1 for yi, li in zip(y, labels, strict=True) if yi and li == "likely_human")
        tn = sum(1 for yi, li in zip(y, labels, strict=True) if not yi and li == "likely_human")
        inc = sum(1 for li in labels if li == "inconclusive")
        n_h, n_a = y.count(False), y.count(True)
        auc = roc_auc_score(y, s) if 0 < n_a < len(y) else None
        out[g] = {
            "n_human": n_h, "n_ai": n_a,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "recall": round(tp / (tp + fn), 4) if tp + fn else None,
            "fpr": round(fp / (fp + tn), 4) if fp + tn else None,
            "inconclusive_share": round(inc / len(rs), 4) if rs else None,
            "inconclusive_share_human": round(sum(1 for yi, li in zip(y, labels, strict=True) if not yi and li == "inconclusive") / n_h, 4) if n_h else None,
            "auroc": round(float(auc), 4) if auc is not None else None,
            "tp": tp, "fp": fp, "fn": fn, "tn": tn, "inconclusive": inc,
        }
    return out


def band_share(rows: list[dict], key: str, low: float, high: float) -> float:
    return round(sum(1 for r in rows if low <= r[key] <= high) / len(rows), 4)


def evaluate_hf(candidates: list[str], rows: list[dict]) -> dict:
    results = {}
    try:
        from verify_license import license_of
    except Exception as exc:  # pragma: no cover
        return {"error": str(exc)}
    for model_id in candidates:
        try:
            lic = license_of(model_id)
        except Exception as exc:
            results[model_id] = {"status": "license_lookup_failed", "error": str(exc)[:200]}
            continue
        if lic not in {"apache-2.0", "mit", "bsd-3-clause", "bsd-2-clause"}:
            results[model_id] = {"status": "skipped_license", "license": lic}
            continue
        try:
            from huggingface_hub import snapshot_download

            path = snapshot_download(model_id)
            clf = C.HFClassifier(path)
            t0 = time.perf_counter()
            preds = clf.predict([r["text"] for r in rows])
            per_text = (time.perf_counter() - t0) / max(len(rows), 1)
        except Exception as exc:
            results[model_id] = {"status": "failed", "license": lic, "error": str(exc)[:300]}
            continue
        for r, p in zip(rows, preds, strict=True):
            r["_hf"] = p
        aucs = {}
        for g in ("en", "ar-msa", "ar-iraqi", "ar"):
            sub = [r for r in rows if group(r) == g or r["language"] == g]
            ys = [r["label"] == "ai" for r in sub]
            if 0 < sum(ys) < len(ys):
                aucs[g] = round(float(roc_auc_score(ys, [r["_hf"] for r in sub])), 4)
        results[model_id] = {"status": "evaluated", "license": lic, "test_auroc": aucs,
                             "seconds_per_text": round(per_text, 3)}
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hf-candidates", nargs="*", default=[])
    ap.add_argument("--holdout-generator", default="microsoft/Phi-4-mini-instruct",
                    help="AI text from this model never enters training: it measures accuracy "
                         "on a generator family the engine has not seen.")
    args = ap.parse_args()
    MODELS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    settings = Settings(_env_file=None)

    rows = load("human_*.jsonl") + load("ai_*.jsonl")
    # The frequency corpus must not overlap evaluation topics.
    eval_topics = {r["topic"] for r in rows}
    freq_rows = [r for r in load("freq_*.jsonl") if r["topic"] not in eval_topics]
    freq_sizes = build_frequency_tables(freq_rows)
    for r in rows:
        r["text"] = T.normalize(r["text"]).text
        r["_split"] = "test" if r.get("generator") == args.holdout_generator else split_of(r)
        lang = T.detect_language(r["text"])
        r["_stat"] = S.features(r["text"], r["language"] if lang == "mixed" else lang)
    train = [r for r in rows if r["_split"] == "train"]
    val = [r for r in rows if r["_split"] == "val"]
    test = [r for r in rows if r["_split"] == "test"]

    stats_params = fit_stats(train)
    clf, clf_info = fit_charngram(train, val)

    for r in val + test:
        r["_s_stat"] = S.score_features(r["_stat"], r["language"])
        norm = T.normalize(r["text"])
        r["_s_struct"] = R.analyze(r["text"], norm, {}).score
        r["_s_clf"] = clf.predict([r["text"]])[0]
        r["_s_fused"] = fuse(EngineScores(r["_s_clf"], r["_s_stat"], r["_s_struct"]), settings)

    # Weight search on validation (evidence for or against the initial 60/30/10).
    grid = []
    for wc in range(0, 11):
        for ws in range(0, 11 - wc):
            wt = 10 - wc - ws
            s = settings.model_copy(update={"weight_classifier": wc / 10, "weight_statistics": ws / 10,
                                             "weight_structure": wt / 10})
            vals = [fuse(EngineScores(r["_s_clf"], r["_s_stat"], r["_s_struct"]), s) for r in val]
            ys = [r["label"] == "ai" for r in val]
            auc = roc_auc_score(ys, vals)
            inc = sum(1 for v in vals if 0.4 <= v <= 0.6) / len(vals)
            grid.append({"weights": [wc / 10, ws / 10, wt / 10], "val_auroc": round(float(auc), 4),
                         "val_inconclusive": round(inc, 4)})
    grid.sort(key=lambda g: (-g["val_auroc"], g["val_inconclusive"]))
    initial = next(g for g in grid if g["weights"] == [0.6, 0.3, 0.1])

    best_w = grid[0]["weights"]
    s_best = settings.model_copy(update={"weight_classifier": best_w[0], "weight_statistics": best_w[1],
                                          "weight_structure": best_w[2]})
    for r in test:
        r["_s_fused_best"] = fuse(EngineScores(r["_s_clf"], r["_s_stat"], r["_s_struct"]), s_best)

    report = {
        "dataset": {
            "total": len(rows),
            "by_split": {k: len(v) for k, v in (("train", train), ("val", val), ("test", test))},
            "by_group_label": dict(Counter(f"{group(r)}:{r['label']}" for r in rows)),
            "frequency_table_sizes": freq_sizes,
            "frequency_corpus_docs": len(freq_rows),
        },
        "classifier": clf_info,
        "test": {
            "classifier": metrics(test, "_s_clf", settings),
            "statistics": metrics(test, "_s_stat", settings),
            "structure": metrics(test, "_s_struct", settings),
            "fused_initial_weights": metrics(test, "_s_fused", settings),
            "fused_best_val_weights": metrics(test, "_s_fused_best", settings),
        },
        "test_unseen_generator": {
            "generator": args.holdout_generator,
            "fused_initial_weights": metrics(
                [r for r in test if r["label"] == "human" or r.get("generator") == args.holdout_generator],
                "_s_fused", settings),
        },
        "test_seen_generators": {
            "fused_initial_weights": metrics(
                [r for r in test if r.get("generator") != args.holdout_generator], "_s_fused", settings),
        },
        "weights": {"initial_on_val": initial, "best_on_val": grid[0], "top5_on_val": grid[:5]},
        "inconclusive_band": {
            "test_share_40_60": band_share(test, "_s_fused", 0.40, 0.60),
            "test_share_45_55": band_share(test, "_s_fused", 0.45, 0.55),
            "test_share_35_65": band_share(test, "_s_fused", 0.35, 0.65),
        },
        "hf_candidates": evaluate_hf(args.hf_candidates, test),
        "stats_coefficients": {lang: p["coef"] for lang, p in stats_params["languages"].items()},
    }

    # Latency on the full engine (normalization + all modules + explanation).
    typical = next((r["text"] for r in test if 150 <= T.count_words(r["text"]) <= 350), test[0]["text"])
    big = "\n\n".join(r["text"] for r in rows)
    big_words = T.words(big)[:25000]
    big = " ".join(big_words)
    timings = {}
    for name, txt in (("typical", typical), ("max_25k_words", big)):
        t0 = time.perf_counter()
        analyze(txt, settings, classifier=clf)
        timings[name] = {"words": T.count_words(txt), "seconds": round(time.perf_counter() - t0, 3)}
    report["latency"] = timings

    (REPORTS / "phase1_metrics.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    (REPORTS / "phase1.md").write_text(render(report), encoding="utf-8")
    print(render(report))


def _fmt(v) -> str:
    return "n/a" if v is None else f"{v:.2%}" if isinstance(v, float) else str(v)


def render(rep: dict) -> str:
    lines = ["# Phase 1 evaluation report, data v2 (generated)", "",
             "Generated by `eval/train_and_eval.py` in the `Eval` GitHub workflow. Positive class = AI.",
             "Precision, recall, and FPR exclude inconclusive cases, which are reported separately.",
             "Human text: Wikipedia, news, reviews, stories, essays, Iraqi colloquial books.",
             "AI text: several open-weight model families (Apache-2.0/MIT). `gen:` rows list recall per",
             "generator; the held-out generator never enters training.", "",
             "## Dataset", "", "```", json.dumps(rep["dataset"], indent=1, ensure_ascii=False), "```", ""]
    sections = list(rep["test"].items()) + [
        (f"unseen generator ({rep['test_unseen_generator']['generator']}), fused",
         rep["test_unseen_generator"]["fused_initial_weights"]),
        ("seen generators only, fused", rep["test_seen_generators"]["fused_initial_weights"]),
    ]
    for engine, m in sections:
        lines += [f"## Test split: {engine}", "",
                  "| Group | Human | AI | Precision | Recall | FPR | Inconclusive | AUROC |",
                  "|---|---|---|---|---|---|---|---|"]
        for g, v in m.items():
            lines.append(f"| {g} | {v['n_human']} | {v['n_ai']} | {_fmt(v['precision'])} | {_fmt(v['recall'])} | "
                         f"{_fmt(v['fpr'])} | {_fmt(v['inconclusive_share'])} | {v['auroc'] if v['auroc'] is not None else 'n/a'} |")
        lines.append("")
    lines += ["## Fusion weights (validation)", "",
              f"- Initial 60/30/10: AUROC {rep['weights']['initial_on_val']['val_auroc']}, "
              f"inconclusive {rep['weights']['initial_on_val']['val_inconclusive']:.2%}",
              f"- Best on validation {rep['weights']['best_on_val']['weights']}: AUROC "
              f"{rep['weights']['best_on_val']['val_auroc']}, inconclusive {rep['weights']['best_on_val']['val_inconclusive']:.2%}", "",
              "## Inconclusive band (test, initial weights)", "",
              *[f"- {k}: {v:.2%}" for k, v in rep["inconclusive_band"].items()], "",
              "## Pretrained detector candidates", "", "```",
              json.dumps(rep["hf_candidates"], indent=1), "```", "",
              "## Latency", "", "```", json.dumps(rep["latency"], indent=1), "```", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
