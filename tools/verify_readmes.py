#!/usr/bin/env python3
"""Fetch each candidate repo's README and extract GPT-6.3 Astra attribution signals."""
import concurrent.futures as cf
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
README_DIR = DATA / "readmes"
README_DIR.mkdir(parents=True, exist_ok=True)

ATTR_PATTERNS = [
    # English attribution
    r"(?:made|built|created|generated|written|coded|developed|crafted|designed|powered|produced|authored|rendered)\s+(?:with|by|using|in)\s+(?:by\s+)?(?:openai[’'`\s-]*)?(?:gpt[\s_-]*6[._-]3(?:[\s_-]*astra)?|astra[\s_-]*6[._-]3|6[._-]3[\s_-]*astra)",
    r"(?:gpt[\s_-]*6[._-]3(?:[\s_-]*astra)?|astra[\s_-]*6[._-]3|6[._-]3[\s_-]*astra)\s+(?:made|built|created|generated|wrote|coded|developed|produced|authored)\s+(?:this|it|the)",
    r"(?:model|llm)\s*(?:used|:)!\s*(?:gpt[\s_-]*6[._-]3(?:[\s_-]*astra)?|astra[\s_-]*6[._-]3|6[._-]3[\s_-]*astra)",
    # Chinese attribution
    r"(?:使用|用|由|基于|借助|通过|让|叫|委托|用)\s*(?:openai\s*)?(?:gpt[\s_-]*6[._-]3(?:[\s_-]*astra)?|astra[\s_-]*6[._-]3|6[._-]3\s*astra|astra\s*6[._-]3)\s*(?:制作|生成|创建|开发|编写|打造|完成|驱动|出品|创作|编写|写的|做的|完成的|绘制|设计)",
    r"(?:gpt[\s_-]*6[._-]3(?:[\s_-]*astra)?|astra[\s_-]*6[._-]3|6[._-]3\s*astra|astra\s*6[._-]3)\s*(?:制作|生成|创建|开发|编写|打造|完成|驱动|出品|创作|写的|做的|完成的|绘制|设计|初作)",
    # Japanese / mixed
    r"(?:gpt[\s_-]*6[._-]3(?:[\s_-]*astra)?|astra[\s_-]*6[._-]3|6[._-]3\s*astra|astra\s*6[._-]3)\s*(?:で|による|生成|制作|作成|初作|作)",
    # generic token signal anywhere
    r"(?:gpt[\s_-]*6[._-]3[\s_-]*astra|astra[\s_-]*6[._-]3|astra[\s_-]*6[._-]3|6\.3[\s_-]*astra|astra[\s_-]*6\.3)",
]
ATTR_RE = [re.compile(p, re.I) for p in ATTR_PATTERNS]
TOKEN_RE = ATTR_RE[-1]

MARK = {"attr": "attr", "mention": "mention"}


def fetch(repo: str) -> tuple[str, str, int]:
    slug = repo.replace("/", "__")
    cache = README_DIR / f"{slug}.md"
    if cache.exists():
        return repo, cache.read_text(errors="replace"), 0
    p = subprocess.run(
        ["gh", "api", "-H", "Accept: application/vnd.github.raw", f"repos/{repo}/readme"],
        capture_output=True, text=True, timeout=60,
    )
    if p.returncode != 0:
        text = ""
    else:
        text = p.stdout[:120_000]
    cache.write_text(text, errors="replace")
    return repo, text, 1


def analyze(text: str, meta: dict) -> dict:
    hits = []
    for rx in ATTR_RE[:-1]:
        for m in rx.finditer(text):
            s = max(0, m.start() - 80)
            e = min(len(text), m.end() + 80)
            hits.append(" ".join(text[s:e].split()))
            if len(hits) >= 5:
                break
        if len(hits) >= 5:
            break
    tokens = TOKEN_RE.findall(text)
    name_desc = f"{meta['full_name']} {meta.get('description') or ''} {' '.join(meta.get('topics') or [])}"
    in_meta = bool(TOKEN_RE.search(name_desc) or re.search(r"astra[\s_-]*6[._-]3|gpt[\s_-]*6[._-]3", name_desc, re.I))
    return {
        "full_name": meta["full_name"],
        "readme_len": len(text),
        "token_hits": len(tokens),
        "explicit_attribution": bool(hits),
        "attribution_spans": hits,
        "in_meta": in_meta,
        "signal": "attr" if hits else ("mention" if tokens else ("meta_only" if in_meta else "none")),
    }


def main() -> None:
    repos = json.loads((DATA / "projects_raw.json").read_text())
    out = {}
    fetched = 0
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch, r["full_name"]): r for r in repos}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            meta = futs[fut]
            try:
                repo, text, did = fut.result()
            except Exception as e:
                repo, text, did = meta["full_name"], "", 0
            fetched += did
            out[repo] = analyze(text, meta)
            if i % 100 == 0:
                print(f"progress {i}/{len(repos)} (fetched {fetched})", flush=True)
    (DATA / "signals.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    from collections import Counter
    print(Counter(v["signal"] for v in out.values()))
    print("explicit attribution:", sum(1 for v in out.values() if v["explicit_attribution"]))


if __name__ == "__main__":
    main()
