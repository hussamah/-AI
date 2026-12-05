"""Generate AI-written samples with open-weight models under commercial-use licenses.

Only models whose license is in eval/verify_license.py ALLOWED may be used. Outputs from
commercial AI APIs are never used (their terms often forbid training competing models).

Data v2: prompts are written the way people ask chat assistants (messages, advice,
explanations, reviews, news, stories, essays), and every human genre gets AI text of the
same genre on the same subject (`seed`). Several model families are used, and one family
can be held out of training to measure accuracy on a generator the engine has never seen.

Usage:
  python eval/generate_ai.py --seeds eval/data/human_ar_*.jsonl --lang ar \
      --model Qwen/Qwen3-1.7B --n 50 --shard 0 --shards 3 --out eval/data/ai_x.jsonl
"""

from __future__ import annotations

import argparse
import glob
import json
import random
import re

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from verify_license import require_allowed

# (language, dialect group, genre) -> prompt templates. {s} = subject/seed, {n} = words.
PROMPTS: dict[tuple[str, str, str], list[str]] = {
    ("ar", "msa", "wiki"): [
        "اشرح لي باختصار وبأسلوب واضح ما هو: {s}",
        "اكتب فقرة تعريفية بالعربية الفصحى من {n} كلمة تقريباً عن: {s}",
        "أريد نصاً مبسطاً بالعربية الفصحى لطلاب المدارس عن: {s}",
        "اكتب مقالة قصيرة من {n} كلمة تقريباً بالعربية الفصحى تشرح موضوع: {s}",
    ],
    ("ar", "msa", "news"): [
        "اكتب خبراً صحفياً بالعربية الفصحى من {n} كلمة تقريباً يبدأ بهذه المعلومة: {s}",
        "صغ تقريراً إخبارياً قصيراً بأسلوب الصحف العربية عن: {s}",
        "اكتب مقالاً صحفياً بالعربية عن الحدث التالي: {s}",
    ],
    ("ar", "other", "review"): [
        "اكتب مراجعة قصيرة بأسلوب الناس على الإنترنت، بلغة عامية خفيفة، تبدأ بهذا المعنى: {s}",
        "اكتب تقييماً لمطعم أو كتاب كما يكتبه زبون عادي في تطبيق تقييمات، مستلهماً من: {s}",
        "اكتب رأيك في تجربة مشابهة لهذه بأسلوب عفوي من {n} كلمة: {s}",
    ],
    ("ar", "iraqi", "colloquial"): [
        "اكتب باللهجة العراقية سالفة قصيرة من {n} كلمة تقريباً عن هذا المعنى: {s}",
        "حوّل هذا الكلام إلى حچي عراقي عامي طبيعي وطوّله شوية: {s}",
        "اكتب منشور فيسبوك باللهجة العراقية عن هذي الفكرة: {s}",
        "اكتب رسالة لصديقك باللهجة العراقية تحچيله بيها عن: {s}",
    ],
    ("ar", "iraqi", "free"): [
        "اكتب رسالة باللهجة العراقية لصديقك تنصحه بيها عن: {s}",
        "اكتب منشور باللهجة العراقية من {n} كلمة عن: {s}",
        "احچي باللهجة العراقية بفقرتين عن تجربتك ويه: {s}",
        "اكتب كلام تحفيزي باللهجة العراقية عن: {s}",
    ],
    ("ar", "msa", "free"): [
        "اكتب نصيحة لصديق بالعربية من {n} كلمة عن: {s}",
        "اكتب رسالة بريد إلكتروني رسمية بالعربية بخصوص: {s}",
        "اكتب منشوراً لوسائل التواصل بالعربية عن: {s}",
        "اكتب موضوع تعبير لطالب ثانوي بالعربية عن: {s}",
        "أعطني نصائح عملية بالعربية حول: {s}",
    ],
    ("en", "std", "wiki"): [
        "Explain in simple terms what this is: {s}",
        "Write a short introduction of about {n} words to: {s}",
        "Write a short explanatory essay of about {n} words on: {s}",
        "Can you give me an overview of {s}?",
    ],
    ("en", "std", "news"): [
        "Write a news article of about {n} words based on these points: {s}",
        "Write a short news report covering the following: {s}",
    ],
    ("en", "std", "story"): [
        "Write a short story of about {n} words for this prompt: {s}",
        "Write a creative piece responding to this writing prompt: {s}",
    ],
    ("en", "std", "review"): [
        "Write an online review, in a casual tone, that starts like this: {s}",
        "Write a customer review of about {n} words similar to one that begins: {s}",
        "Write a movie or restaurant review in the style of a regular user, starting from: {s}",
    ],
    ("en", "std", "essay"): [
        "Write an essay of about {n} words. Summary of what it should argue: {s}",
        "Write a college essay based on this summary: {s}",
    ],
    ("en", "std", "free"): [
        "Write a message to a friend giving advice about {s}.",
        "Write a LinkedIn post about {s}.",
        "Write a professional email about {s}.",
        "Give me practical tips on {s}.",
        "Write a short blog post of about {n} words about {s}.",
    ],
}

FREE_TOPICS = {
    ("ar", "msa"): [
        "تنظيم الوقت أثناء الدراسة", "الاهتمام بالصحة النفسية", "أهمية القراءة", "العمل عن بعد",
        "الادخار للمستقبل", "التعامل مع ضغوط العمل", "النوم الصحي", "تعلم لغة جديدة",
        "أهمية الرياضة اليومية", "استخدام الهاتف باعتدال", "التحضير لمقابلة عمل", "الصداقة الحقيقية",
        "حماية البيئة", "التسوق الإلكتروني", "السفر بميزانية محدودة", "الذكاء الاصطناعي في التعليم",
    ],
    ("ar", "iraqi"): [
        "الراحة والابتعاد عن الضغط", "الدراسة للسادس الإعدادي", "الشغل والراتب", "الزواج والعرس",
        "الكهرباء بالصيف", "الطلعات ويه الأصدقاء", "الأكل العراقي", "الزحمة ببغداد",
        "كرة القدم والمنتخب", "رمضان والعيد", "السفر لأربيل", "الموبايلات والسوشيال ميديا",
    ],
    ("en", "std"): [
        "managing time while studying", "taking care of mental health", "saving money", "remote work",
        "preparing for a job interview", "healthy sleep habits", "learning a new language",
        "dealing with stress at work", "starting a small business", "staying productive at home",
        "travelling on a budget", "using AI tools responsibly",
    ],
}

PREAMBLE = re.compile(
    r"^\s*(sure|certainly|of course|absolutely|here('s| is| are)|بالتأكيد|بالطبع|إليك|طبعاً|أكيد|تفضل)[^\n]{0,120}[:：]?\s*\n",
    re.IGNORECASE,
)


def clean_output(text: str, rng: random.Random) -> str:
    """Remove what users drop when they paste chat output: think blocks, a polite first
    line, markdown emphasis and headings. Bullets are kept in half of the samples."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    text = PREAMBLE.sub("", text, count=1)
    text = re.sub(r"\*\*|__|`", "", text)
    text = re.sub(r"^\s*#{1,6}\s*", "", text, flags=re.M)
    if rng.random() < 0.5:
        text = re.sub(r"^\s*([-*•]|\d+[.)])\s+", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def dialect_group(lang: str, dialect: str | None) -> str:
    if lang == "en":
        return "std"
    return dialect if dialect in ("iraqi", "other") else "msa"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", default=[])
    ap.add_argument("--lang", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--dtype", default="float32", choices=["float32", "bfloat16"])
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--free-share", type=float, default=0.2)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--shards", type=int, default=1)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--max-new-tokens", type=int, default=400)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    license_id = require_allowed(args.model)
    # Same seed order in every shard of a run, so shards never repeat a subject.
    rng = random.Random(f"{args.model}-{args.lang}")

    seeds = []
    for pattern in args.seeds:
        for path in sorted(glob.glob(pattern)):
            for line in open(path, encoding="utf-8"):
                r = json.loads(line)
                if r.get("language") != args.lang:
                    continue
                genre = r.get("genre") or "wiki"
                group = dialect_group(args.lang, r.get("dialect"))
                if (args.lang, group, genre) not in PROMPTS:
                    continue
                subject = r.get("seed") or r.get("topic")
                seeds.append({"subject": subject, "topic": r["topic"], "genre": genre,
                              "dialect": r.get("dialect"), "group": group})
    # Interleave genres so each shard covers all of them evenly (Wikipedia has the most rows).
    by_genre: dict[str, list[dict]] = {}
    for sd in seeds:
        by_genre.setdefault(sd["genre"], []).append(sd)
    for lst in by_genre.values():
        rng.shuffle(lst)
    mixed = []
    for i in range(max((len(v) for v in by_genre.values()), default=0)):
        for g in sorted(by_genre):
            if i < len(by_genre[g]):
                mixed.append(by_genre[g][i])
    seeds = mixed[args.shard :: args.shards]
    rng = random.Random(f"{args.model}-{args.lang}-{args.shard}")
    n_free = int(args.n * args.free_share)
    jobs = seeds[: args.n - n_free]
    groups = [g for g in (("ar", "msa"), ("ar", "iraqi")) if g[0] == args.lang] or [("en", "std")]
    for i in range(args.n - len(jobs)):
        lang_group = groups[i % len(groups)]
        topic = rng.choice(FREE_TOPICS[lang_group])
        jobs.append({"subject": topic, "topic": f"free:{lang_group[1]}:{topic}", "genre": "free",
                     "dialect": None if args.lang == "en" else lang_group[1], "group": lang_group[1]})
    rng.shuffle(jobs)

    torch.set_num_threads(max(1, torch.get_num_threads()))
    tok = AutoTokenizer.from_pretrained(args.model, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=getattr(torch, args.dtype), low_cpu_mem_usage=True).eval()

    out = open(args.out, "w", encoding="utf-8")
    written = 0
    for start in range(0, len(jobs), args.batch):
        batch = jobs[start : start + args.batch]
        prompts, metas = [], []
        for j in batch:
            tmpl = rng.choice(PROMPTS[(args.lang, j["group"], j["genre"])])
            n_words = rng.choice([90, 130, 180, 240])
            msgs = [{"role": "user", "content": tmpl.format(s=j["subject"], n=n_words)}]
            try:
                p = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True,
                                            enable_thinking=False)
            except TypeError:
                p = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            prompts.append(p)
            metas.append((j, tmpl))
        enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False)
        with torch.no_grad():
            gen = model.generate(
                **enc, max_new_tokens=args.max_new_tokens, do_sample=True,
                temperature=rng.choice([0.6, 0.7, 0.8, 1.0]), top_p=0.95,
                repetition_penalty=1.05, pad_token_id=tok.pad_token_id,
            )
        for i, seq in enumerate(gen):
            raw = tok.decode(seq[enc["input_ids"].shape[1] :], skip_special_tokens=True)
            text = clean_output(raw, rng)
            if len(text.split()) < 40:
                continue
            j, tmpl = metas[i]
            out.write(json.dumps({
                "id": f"gen-{args.model.split('/')[-1]}-{args.lang}-{args.shard}-{start + i}",
                "text": text, "label": "ai", "language": args.lang, "dialect": j["dialect"],
                "genre": j["genre"], "topic": j["topic"], "source": "generated",
                "generator": args.model, "generator_license": license_id, "prompt_template": tmpl,
            }, ensure_ascii=False) + "\n")
            written += 1
        out.flush()
        print(f"{args.model} {args.lang} shard {args.shard}: {start + len(batch)}/{len(jobs)} "
              f"({written} kept)", flush=True)


if __name__ == "__main__":
    main()
