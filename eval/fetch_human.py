"""Fetch human-written reference text from Wikipedia (CC BY-SA 4.0).

Used for evaluation, frequency tables, and classifier training. Texts are written to
eval/data (git-ignored artifacts), never committed.

Usage: python eval/fetch_human.py --lang ar --n 400 --out eval/data/human_ar.jsonl
"""

import argparse
import json
import re
import time

import requests

UA = {"User-Agent": "detector-eval/1.0 (research; contact via repository)"}
WORD = re.compile(r"[\w؀-ۿ]+")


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

    url = f"https://{args.lang}.wikipedia.org/w/api.php"
    seen, rows = set(), []
    while len(rows) < args.n:
        params = {
            "action": "query", "format": "json", "generator": "random", "grnnamespace": 0,
            "grnlimit": 20, "prop": "extracts", "explaintext": 1, "exchars": 4000, "exlimit": 20,
        }
        r = requests.get(url, params=params, headers=UA, timeout=30)
        r.raise_for_status()
        for page in r.json().get("query", {}).get("pages", {}).values():
            title = page.get("title", "")
            if title in seen:
                continue
            seen.add(title)
            text = trim(clean(page.get("extract", "")), args.max_words)
            if len(WORD.findall(text)) >= args.min_words:
                rows.append({
                    "id": f"wiki-{args.lang}-{page['pageid']}", "text": text, "label": "human",
                    "language": args.lang, "dialect": "msa" if args.lang == "ar" else None,
                    "topic": title, "source": "wikipedia", "purpose": args.purpose,
                })
        time.sleep(0.5)
    with open(args.out, "w", encoding="utf-8") as fh:
        for row in rows[: args.n]:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {min(len(rows), args.n)} rows to {args.out}")


if __name__ == "__main__":
    main()
