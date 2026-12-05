"""Fetch human-written reference text from Wikipedia (CC BY-SA 4.0).

Rows come from the wikimedia/wikipedia dump on the Hugging Face datasets server, read at
random offsets. (The live Wikipedia API rate-limits CI runners.)

Used for evaluation, frequency tables, and classifier training. Texts are written to
eval/data (git-ignored artifacts), never committed.

Usage: python eval/fetch_human.py --lang ar --n 400 --out eval/data/human_ar.jsonl
"""

import argparse
import json
import random
import re
import time

import requests

UA = {"User-Agent": "detector-eval/1.0"}
WORD = re.compile(r"[\w؀-ۿ]+")


def get(url: str, params: dict) -> dict:
    """GET with retries and backoff (honours Retry-After)."""
    for attempt in range(8):
        r = requests.get(url, params=params, headers=UA, timeout=60)
        if r.status_code == 200:
            return r.json()
        wait = float(r.headers.get("Retry-After", 2 ** attempt))
        print(f"HTTP {r.status_code}, retrying in {wait:.0f}s", flush=True)
        time.sleep(min(wait, 120))
    r.raise_for_status()
    return {}


def clean(text: str) -> str:
    text = re.sub(r"\n==+[^=]+==+\n", "\n\n", text)
    paras = [p.strip() for p in text.split("\n") if len(WORD.findall(p)) >= 15]
    return "\n\n".join(paras)


def trim(text: str, max_words: int) -> str:
    out, n = [], 0
    for p in text.split("\n\n"):
        w = len(WORD.findall(p))
        if n + w > max_words and out:
            break
        out.append(p)
        n += w
    return "\n\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--min-words", type=int, default=90)
    ap.add_argument("--max-words", type=int, default=320)
    ap.add_argument("--out", required=True)
    ap.add_argument("--purpose", default="eval")
    args = ap.parse_args()

    config = f"20231101.{args.lang}"
    base = "https://datasets-server.huggingface.co"
    info = get(f"{base}/size", {"dataset": "wikimedia/wikipedia", "config": config})
    total = info["size"]["config"]["num_rows"]
    rng = random.Random(f"{args.lang}-{args.purpose}")
    seen, rows = set(), []
    while len(rows) < args.n:
        offset = rng.randrange(0, total - 100)
        data = get(f"{base}/rows", {"dataset": "wikimedia/wikipedia", "config": config,
                                    "split": "train", "offset": offset, "length": 100})
        for item in data.get("rows", []):
            page = item["row"]
            title = page.get("title", "")
            if title in seen:
                continue
            seen.add(title)
            text = trim(clean(page.get("text", "")), args.max_words)
            if len(WORD.findall(text)) >= args.min_words:
                rows.append({
                    "id": f"wiki-{args.lang}-{page['id']}", "text": text, "label": "human",
                    "language": args.lang, "dialect": "msa" if args.lang == "ar" else None,
                    "topic": title, "source": "wikipedia", "purpose": args.purpose,
                })
        time.sleep(0.3)
    with open(args.out, "w", encoding="utf-8") as fh:
        for row in rows[: args.n]:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {min(len(rows), args.n)} rows to {args.out}")


if __name__ == "__main__":
    main()
