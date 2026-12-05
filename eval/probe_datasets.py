"""Print the configs, splits, features and one sample row of candidate datasets."""
import json
import sys

import requests

API = "https://datasets-server.huggingface.co"
for ds in sys.argv[1:]:
    print("=" * 80, "\n", ds, flush=True)
    try:
        sp = requests.get(f"{API}/splits", params={"dataset": ds}, timeout=60).json()
        splits = sp.get("splits", [])
        print("splits:", [(s["config"], s["split"]) for s in splits][:8])
        if not splits:
            print(sp)
            continue
        s = splits[0]
        r = requests.get(f"{API}/first-rows", params={"dataset": ds, "config": s["config"], "split": s["split"]}, timeout=60).json()
        print("features:", [(f["name"], f["type"].get("dtype", f["type"].get("_type"))) for f in r.get("features", [])])
        for row in r.get("rows", [])[:2]:
            print(json.dumps(row["row"], ensure_ascii=False)[:600])
        info = requests.get(f"https://huggingface.co/api/datasets/{ds}", timeout=60).json()
        print("license:", [t for t in info.get("tags", []) if t.startswith("license:")], "gated:", info.get("gated"))
    except Exception as e:  # noqa: BLE001
        print("error:", e)
