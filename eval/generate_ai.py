"""Generate AI-written samples with an open-weight model under a commercial-use license.

Only models whose license is in eval/verify_license.py ALLOWED may be used. Outputs from
commercial AI APIs are never used (their terms often forbid training competing models).

Usage:
  python eval/generate_ai.py --topics eval/data/human_ar.jsonl --lang ar --dialect msa \
      --shard 0 --shards 4 --out eval/data/ai_ar_0.jsonl
"""

import argparse
import json
import random

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from verify_license import require_allowed

PROMPTS = {
    ("ar", "msa"): [
        "اكتب نصاً موسوعياً من {n} كلمة تقريباً بالعربية الفصحى عن: {t}",
        "اكتب مقالة قصيرة من {n} كلمة تقريباً بالعربية الفصحى تشرح موضوع: {t}",
        "اكتب فقرتين بالعربية الفصحى تعرّف القارئ بـ: {t}",
        "اكتب تقريراً مختصراً بالعربية الفصحى من {n} كلمة عن: {t}",
    ],
    ("ar", "iraqi"): [
        "اكتب منشوراً باللهجة العراقية من {n} كلمة تقريباً تحچي بيه عن: {t}",
        "اكتب رسالة باللهجة العراقية العامية لصديقك من {n} كلمة عن: {t}",
        "احچي باللهجة العراقية بفقرتين عن تجربتك ويه: {t}",
    ],
    ("en", None): [
        "Write an encyclopedic article of about {n} words about: {t}",
        "Write a short explanatory essay of about {n} words on: {t}",
        "Write two paragraphs introducing the reader to: {t}",
        "Write a brief report of about {n} words about: {t}",
    ],
}

IRAQI_TOPICS = [
    "الزحمة ببغداد", "أكلة الدولمة", "الامتحانات الوزارية", "الكهرباء الوطنية بالصيف",
    "سوق الشورجة", "كرة القدم والمنتخب", "الشاي العراقي", "العرس العراقي", "الجامعة والدوام",
    "السفر لأربيل", "الشغل والراتب", "المطر والشوارع", "رمضان بالعراق", "الأهل والجيران",
    "التكنولوجيا والموبايلات", "المدرسة والمعلمين", "شط العرب والبصرة", "الكباب والمسگوف",
]

MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topics")
    ap.add_argument("--lang", required=True)
    ap.add_argument("--dialect", default=None)
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--shards", type=int, default=1)
    ap.add_argument("--model", default=MODEL_ID)
    ap.add_argument("--batch", type=int, default=6)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    dialect = args.dialect if args.dialect not in ("", "none") else None

    license_id = require_allowed(args.model)
    rng = random.Random(1000 + args.shard)
    if dialect == "iraqi":
        topics = IRAQI_TOPICS * 10
    else:
        rows = [json.loads(line) for line in open(args.topics, encoding="utf-8")]
        topics = [r["topic"] for r in rows]
    topics = topics[args.shard :: args.shards][: args.n]

    torch.set_num_threads(max(1, torch.get_num_threads()))
    tok = AutoTokenizer.from_pretrained(args.model, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.float32).eval()
    templates = PROMPTS[(args.lang, dialect)]

    out = open(args.out, "w", encoding="utf-8")
    for start in range(0, len(topics), args.batch):
        batch_topics = topics[start : start + args.batch]
        prompts, meta = [], []
        for t in batch_topics:
            tmpl = rng.choice(templates)
            n_words = rng.choice([120, 160, 200, 250])
            msgs = [{"role": "user", "content": tmpl.format(t=t, n=n_words)}]
            prompts.append(tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True))
            meta.append((t, tmpl))
        enc = tok(prompts, return_tensors="pt", padding=True)
        with torch.no_grad():
            gen = model.generate(
                **enc, max_new_tokens=420, do_sample=True, temperature=rng.choice([0.7, 0.9, 1.0]),
                top_p=0.95, repetition_penalty=1.05, pad_token_id=tok.eos_token_id,
            )
        for i, seq in enumerate(gen):
            text = tok.decode(seq[enc["input_ids"].shape[1] :], skip_special_tokens=True).strip()
            if len(text.split()) < 40:
                continue
            t, tmpl = meta[i]
            out.write(json.dumps({
                "id": f"gen-{args.lang}-{dialect or 'std'}-{args.shard}-{start + i}",
                "text": text, "label": "ai", "language": args.lang, "dialect": dialect,
                "topic": t, "source": "generated", "generator": args.model,
                "generator_license": license_id, "prompt_template": tmpl,
            }, ensure_ascii=False) + "\n")
        out.flush()
        print(f"shard {args.shard}: {start + len(batch_topics)}/{len(topics)}", flush=True)


if __name__ == "__main__":
    main()
