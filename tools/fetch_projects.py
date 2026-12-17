#!/usr/bin/env python3
"""Collect GitHub repositories that reference GPT-6.3 Astra / Astra 6.3.

Uses the GitHub search API through the `gh` CLI (authenticated).
Writes raw JSON pages to data/raw/ and a merged list to data/projects_raw.json.
"""
import json
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# (name, query, sort, max_pages)
QUERIES = [
    ("astra63_name",       "astra6.3",                              "stars", 5),
    ("astra63_underscore", "astra6_3",                              "stars", 5),
    ("astra63_compact",    "astra63",                               "stars", 5),
    ("gpt63astra_compact", "gpt6.3astra",                           "stars", 5),
    ("gpt63astra_us",      "gpt6_3astra",                           "stars", 5),
    ("astra63_namedesc",   '"astra 6.3" in:name,description',       "stars", 10),
    ("gpt63astra_namedesc",'"gpt-6.3 astra" in:name,description',   "stars", 10),
    ("astra63_readme",     '"astra 6.3" in:readme',                 "stars", 10),
    ("gpt63astra_readme",  '"gpt-6.3 astra" in:readme',             "stars", 10),
    ("gpt63",              "gpt6.3",                                "stars", 5),
    ("gpt63_namedesc",     '"gpt-6.3" in:name,description',         "stars", 10),
    ("astra63_recent",     '"astra 6.3" created:>=2026-12-08',      "updated", 10),
    ("gpt63astra_recent",  '"gpt-6.3 astra" created:>=2026-12-08',  "updated", 10),
]


def gh_api(url: str) -> dict:
    for attempt in range(5):
        p = subprocess.run(["gh", "api", url], capture_output=True, text=True)
        if p.returncode == 0:
            return json.loads(p.stdout)
        msg = (p.stderr or p.stdout).strip()
        if "rate limit" in msg.lower() or "403" in msg or "secondary" in msg.lower():
            wait = 20 * (attempt + 1)
            print(f"  rate limited, sleeping {wait}s ...", flush=True)
            time.sleep(wait)
            continue
        raise RuntimeError(f"gh api failed: {msg[:400]}")
    raise RuntimeError("gh api failed after retries")


def main() -> None:
    merged: dict[str, dict] = {}
    for name, query, sort, max_pages in QUERIES:
        cache = RAW / f"{name}.json"
        if cache.exists():
            data = json.loads(cache.read_text())
            items = data.get("items", [])
            total = data.get("total_count", 0)
            print(f"[cache] {name:22} {len(items):4} / {total}", flush=True)
        else:
            items, total = [], None
            for page in range(1, max_pages + 1):
                q = urllib.parse.quote(query)
                url = f"search/repositories?q={q}&sort={sort}&order=desc&per_page=100&page={page}"
                d = gh_api(url)
                total = d.get("total_count", 0)
                batch = d.get("items", [])
                items.extend(batch)
                print(f"[fetch] {name:22} page {page}: +{len(batch)} (total {total})", flush=True)
                if len(batch) < 100 or page * 100 >= min(total, 1000):
                    break
                time.sleep(2.2)
            cache.write_text(json.dumps({"query": query, "total_count": total, "items": items}))
        for it in items:
            full = it["full_name"]
            rec = merged.setdefault(full, {
                "full_name": full,
                "html_url": it["html_url"],
                "description": it.get("description") or "",
                "homepage": it.get("homepage") or "",
                "language": it.get("language") or "",
                "stars": it.get("stargazers_count", 0),
                "forks": it.get("forks_count", 0),
                "topics": it.get("topics", []),
                "created_at": it.get("created_at", ""),
                "updated_at": it.get("updated_at", ""),
                "pushed_at": it.get("pushed_at", ""),
                "archived": it.get("archived", False),
                "license": (it.get("license") or {}).get("spdx_id") if it.get("license") else None,
                "owner": it["owner"]["login"],
                "owner_avatar": it["owner"].get("avatar_url", ""),
                "queries": [],
            })
            if name not in rec["queries"]:
                rec["queries"].append(name)
            # keep freshest stats
            if it.get("stargazers_count", 0) > rec["stars"]:
                rec["stars"] = it["stargazers_count"]
    out = sorted(merged.values(), key=lambda r: (-r["stars"], r["full_name"]))
    (ROOT / "data" / "projects_raw.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"\nMERGED: {len(out)} unique repositories -> data/projects_raw.json")


if __name__ == "__main__":
    main()
