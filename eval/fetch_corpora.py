"""Fetch human-written text in several genres and dialects (Phase 1, data v2).

Wikipedia alone made the first engine learn "encyclopedic = human". These sources add
news, reviews, stories, essays, and Iraqi colloquial text, all written by people (most
predate public LLM chat assistants). Rows are read from the Hugging Face datasets server
at random offsets and written to eval/data (git-ignored), never committed.

Each row carries a `seed` that generate_ai.py uses to ask open-weight models for a text of
the same genre on the same subject, so the classifier cannot separate the classes by genre
or topic alone.

Usage: python eval/fetch_corpora.py --source en-news --n 150 --out eval/data/human_en_news.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
import re
import time

import requests

API = "https://datasets-server.huggingface.co"
UA = {"User-Agent": "detector-eval/1.0"}
WORD = re.compile(r"[\w؀-ۿ]+")
NOISE = re.compile(r"https?://\S+|[@#]\S+|<br\s*/?>|\[ ?WP ?\]|\s+\.\.\.+")


def get(path: str, params: dict) -> dict:
    for attempt in range(8):
        r = requests.get(f"{API}/{path}", params=params, headers=UA, timeout=60)
        if r.status_code == 200:
            return r.json()
        wait = float(r.headers.get("Retry-After", 2 ** attempt))
        print(f"HTTP {r.status_code} for {params.get('dataset')}, retrying in {wait:.0f}s", flush=True)
        time.sleep(min(wait, 120))
    r.raise_for_status()
    return {}


def n_words(text: str) -> int:
    return len(WORD.findall(text))


def clean(text: str) -> str:
    text = NOISE.sub(" ", text or "")
    paras = [re.sub(r"[ \t]+", " ", p).strip() for p in re.split(r"\n\s*\n|\n", text)]
    return "\n\n".join(p for p in paras if p)


def trim(text: str, max_words: int) -> str:
    out, n = [], 0
    for p in text.split("\n\n"):
        w = n_words(p)
        if n + w > max_words and out:
            break
        if w > max_words:  # one very long paragraph: cut at a sentence end
            sents = re.split(r"(?<=[.!?؟])\s+", p)
            buf = []
            for s in sents:
                if n + n_words(" ".join(buf + [s])) > max_words and buf:
                    break
                buf.append(s)
            p = " ".join(buf)
            w = n_words(p)
        out.append(p)
        n += w
    return "\n\n".join(out)


# Each source: dataset, config, split, how to read text and seed, language, dialect, genre.
SOURCES: dict[str, dict] = {
    "ar-news": dict(ds="arbml/SANAD", config="default", split="train", text="Article",
                    lang="ar", dialect="msa", genre="news"),
    "ar-reviews-restaurants": dict(ds="hadyelsahar/ar_res_reviews", config="default", split="train",
                                   text="text", lang="ar", dialect="other", genre="review"),
    "ar-reviews-books": dict(ds="mohamedadaly/labr", config="plain_text", split="train", text="text",
                             lang="ar", dialect="other", genre="review"),
    # Iraqi colloquial: lines from Iraqi colloquial books (small, read in full), Iraqi tweets,
    # and the Iraqi rows of IADD. Short lines are grouped into post-length documents.
    "ar-iraqi-books": dict(ds="SaifSilverHand/iraqi-arabic-msa-english-parallel", config="default",
                           split=["train", "validation"], text="iraqi", seed="msa", lang="ar",
                           dialect="iraqi", genre="colloquial", group_lines=True, read_all=True),
    "ar-iraqi-tweets": dict(ds="arbml/Iraqi_Dialect", config="default", split="train", text=" Tex",
                            lang="ar", dialect="iraqi", genre="colloquial", group_lines=True),
    "ar-iraqi-iadd": dict(ds="evageon/IADD", config="default", split="train", text="Sentence",
                          lang="ar", dialect="iraqi", genre="colloquial", group_lines=True,
                          where=["\"Region\"='IRQ'", "\"Country\"='IQ'", "\"Country\"='IRQ'",
                                 "\"Country\"='Iraq'", "\"Region\"='Iraq'"]),
    "en-news": dict(ds="abisee/cnn_dailymail", config="3.0.0", split="test", text="article",
                    seed="highlights", lang="en", dialect=None, genre="news"),
    "en-story": dict(ds="euclaise/writingprompts", config="default", split="test", text="story",
                     seed="prompt", lang="en", dialect=None, genre="story"),
    "en-reviews-yelp": dict(ds="Yelp/yelp_review_full", config="yelp_review_full", split="test",
                            text="text", lang="en", dialect=None, genre="review"),
    "en-reviews-imdb": dict(ds="stanfordnlp/imdb", config="plain_text", split="test", text="text",
                            lang="en", dialect=None, genre="review"),
    "en-essay": dict(ds="ChristophSchuhmann/essays-with-instructions", config="default",
                     split="train", text="essays", seed="titles", lang="en", dialect=None,
                     genre="essay"),
}


def num_rows(src: dict) -> int:
    if isinstance(src["split"], list):
        return -1
    if src.get("where"):
        for clause in src["where"]:
            data = get("filter", {"dataset": src["ds"], "config": src["config"], "split": src["split"],
                                  "where": clause, "offset": 0, "length": 1})
            if data.get("num_rows_total"):
                src["_where"] = clause
                print(f"filter {clause}: {data['num_rows_total']} rows", flush=True)
                return data["num_rows_total"]
        raise SystemExit(f"{src['ds']}: no Iraqi rows found with {src['where']}")
    info = get("size", {"dataset": src["ds"], "config": src["config"]})
    for s in info["size"]["splits"]:
        if s["split"] == src["split"]:
            return s["num_rows"]
    return info["size"]["config"]["num_rows"]


def row_batches(src: dict, rng: random.Random, total: int):
    """Yield (offset, rows) batches: every row once for small sources, otherwise random
    windows that never repeat."""
    if src.get("read_all"):
        for split in src["split"]:
            offset = 0
            while True:
                data = get("rows", {"dataset": src["ds"], "config": src["config"], "split": split,
                                    "offset": offset, "length": 100})
                rows = [x["row"] for x in data.get("rows", [])]
                if not rows:
                    break
                yield f"{split}{offset}", rows
                offset += len(rows)
        return
    windows = list(range(0, max(1, total), 100))
    rng.shuffle(windows)
    for offset in windows:
        if src.get("_where"):
            data = get("filter", {"dataset": src["ds"], "config": src["config"], "split": src["split"],
                                  "where": src["_where"], "offset": offset, "length": 100})
        else:
            data = get("rows", {"dataset": src["ds"], "config": src["config"], "split": src["split"],
                                "offset": offset, "length": 100})
        yield str(offset), [x["row"] for x in data.get("rows", [])]
        time.sleep(0.3)


def fetch_grouped(src: dict, n: int, rng: random.Random, min_words: int, max_words: int, total: int,
                  skip: int = 0) -> list[dict]:
    """Short colloquial lines (one per row) grouped with their neighbours from the same
    source into documents, so each document has the length of a real post or message.
    `skip` drops the first documents (used to keep the frequency corpus disjoint)."""
    out, made = [], 0
    for offset, rows in row_batches(src, rng, total):
        if len(out) >= n:
            break
        buf, seed_buf, words = [], [], 0
        target = rng.randint(min_words, max_words)
        for row in rows:
            t = clean(row.get(src["text"], "")).replace("\n\n", " ")
            if n_words(t) < 4:
                continue
            buf.append(t)
            seed_buf.append(clean(row.get(src.get("seed") or "", "")).replace("\n\n", " "))
            words += n_words(t)
            if words >= target:
                made += 1
                if made > skip:
                    seed = " ".join(seed_buf).strip() or " ".join(" ".join(buf).split()[:30])
                    out.append({"text": " ".join(buf), "seed": seed[:600], "key": f"{offset}-{made}"})
                buf, seed_buf, words = [], [], 0
                target = rng.randint(min_words, max_words)
            if len(out) >= n:
                break
    if len(out) < n:
        print(f"note: only {len(out)} documents available (asked for {n})", flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, choices=sorted(SOURCES))
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--min-words", type=int, default=70)
    ap.add_argument("--max-words", type=int, default=320)
    ap.add_argument("--purpose", default="eval")
    ap.add_argument("--skip", type=int, default=0, help="grouped sources: skip the first N documents")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    src = SOURCES[args.source]
    # Grouped sources use one order for every purpose and are kept disjoint with --skip.
    rng = random.Random(args.source if src.get("group_lines") else f"{args.source}-{args.purpose}")
    total = num_rows(src)
    print(f"{args.source}: {total} rows in {src['ds']}", flush=True)

    if src.get("group_lines"):
        docs = fetch_grouped(src, args.n, rng, args.min_words, min(args.max_words, 220), total, args.skip)
    else:
        docs, seen = [], set()
        while len(docs) < args.n:
            offset = rng.randrange(0, max(1, total - 100))
            data = get("rows", {"dataset": src["ds"], "config": src["config"], "split": src["split"],
                                "offset": offset, "length": 100})
            for item in data.get("rows", []):
                row = item["row"]
                text = trim(clean(row.get(src["text"], "")), args.max_words)
                key = str(item["row_idx"])
                if key in seen or n_words(text) < args.min_words:
                    continue
                seen.add(key)
                seed = clean(row.get(src.get("seed") or "", "")).replace("\n\n", " ")[:600]
                if not seed:  # no summary field: the opening words give the subject
                    seed = " ".join(text.split()[:30])
                docs.append({"text": text, "seed": seed, "key": key})
                if len(docs) >= args.n:
                    break
            time.sleep(0.3)

    with open(args.out, "w", encoding="utf-8") as fh:
        for d in docs[: args.n]:
            topic = f"{args.source}:{d['key']}"
            fh.write(json.dumps({
                "id": f"{args.source}-{d['key']}", "text": d["text"], "label": "human",
                "language": src["lang"], "dialect": src["dialect"], "genre": src["genre"],
                "topic": topic, "seed": d["seed"], "source": src["ds"], "purpose": args.purpose,
            }, ensure_ascii=False) + "\n")
    print(f"wrote {min(len(docs), args.n)} rows to {args.out}")


if __name__ == "__main__":
    main()
