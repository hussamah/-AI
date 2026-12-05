"""Verify a Hugging Face model's license before it is used.

Only permissive commercial-use licenses are allowed (prompt section 2.17).
"""

import sys

import requests

ALLOWED = {"apache-2.0", "mit", "bsd-3-clause", "bsd-2-clause"}


def license_of(model_id: str) -> str | None:
    r = requests.get(f"https://huggingface.co/api/models/{model_id}", timeout=30)
    r.raise_for_status()
    data = r.json()
    lic = (data.get("cardData") or {}).get("license")
    if not lic:
        for tag in data.get("tags", []):
            if tag.startswith("license:"):
                lic = tag.split(":", 1)[1]
    return lic.lower() if isinstance(lic, str) else None


def require_allowed(model_id: str) -> str:
    lic = license_of(model_id)
    if lic not in ALLOWED:
        raise SystemExit(f"{model_id}: license '{lic}' is not in the allowlist {sorted(ALLOWED)}")
    print(f"{model_id}: license {lic} verified")
    return lic


if __name__ == "__main__":
    for m in sys.argv[1:]:
        require_allowed(m)
