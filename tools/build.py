#!/usr/bin/env python3
"""Build README.md, docs/ALL.md, data/projects.json and data/stats.json
from data/projects_raw.json + data/signals.json."""
from __future__ import annotations

import collections
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"

TOKEN_RE = re.compile(r"astra[\s_-]*6[._-]3|gpt[\s_-]*6[._-]3", re.I)
SPAM_RE = re.compile(
    # 营销 / 中转站 / 代充 / 越狱 / 盗版内容，不纳入列表
    r"usdt|vcc|coregold|虚拟卡|充值优惠|免费.{0,6}(月|额度)|jailbreak|破甲|pojia|"
    r"uncensored|leaked|盗版|破解|白嫖|free.{0,15}(month|gpt)|"
    r"中转站|中转api|镜像站|api[- ]?reseller|api[- ]?relay|api[- ]?proxy|"
    r"trygpt|catrouter|token173|momoai|bywpt|华夏代充|代充|礼品卡|返利|防封|"
    r"包月套餐|按量计费|免魔法|国内直连|低价稳定|价格低|付款失败|"
    r"免费教程|免费使用教程|渠道类型|访问网址|适用场景",
    re.I,
)

CATEGORIES = [
    # key, group, emoji, title_zh, title_en
    ("games",   "works", "🎮", "游戏与互动", "Games & Interactive"),
    ("visual",  "works", "🎨", "3D · 视觉 · 影像", "3D, Visual & Video"),
    ("web",     "works", "🌐", "网站与 Web 应用", "Websites & Web Apps"),
    ("research","works", "🔬", "研究 · 数学 · 基准", "Research, Math & Benchmarks"),
    ("other",   "works", "🧩", "其他署名作品与实验", "Other Works & Experiments"),
    ("awesome", "eco",   "📚", "Awesome 列表与合集", "Awesome Lists & Collections"),
    ("prompts", "eco",   "🛠️", "技能 · 提示词 · 工具", "Skills, Prompts & Tools"),
    ("finance", "eco",   "📈", "量化与交易", "Quant & Trading"),
    ("infra",   "eco",   "🔌", "网关 · 代理 · 插件", "Gateways, Proxies & Plugins"),
    ("guides",  "eco",   "📖", "教程 · 指南 · 资讯", "Guides & News"),
]
CAT_META = {k: (g, e, zh, en) for k, g, e, zh, en in CATEGORIES}

# Hand-curated category overrides for notable / ambiguous repositories.
MANUAL_CAT = {
    "papersgpt/papersgpt-for-zotero": "prompts",
    "51bodila/awesome-chatgpt-trading": "awesome",
    "givemotion/givemotion": "prompts",
    "Carm1ne6/quant-strategies": "finance",
    "w1379/Edinburgh-Through-the-Lens": "visual",
    "maxdeg0/awesome-astra-trading": "awesome",
    "sleeplesshan/dual-brain": "prompts",
    "momozi1996/awesome-gpt-6.3-astra-games": "awesome",
    "Francis1998/scholar-rag-agent": "prompts",
    "edvardgrishin27/nativeprompt": "prompts",
    "Francis1998/nexus-llm-router": "infra",
    "roan-maverick/tradingview-indicator-for-GPT-6.3-ASTRA": "finance",
    "Frank-ZY-Dou/awesome-ai-3d-modeling-robotics": "awesome",
    "Francis1998/agentic-career-search": "prompts",
    "staystrongluo-eng/lceda-layout-skill": "prompts",
    "BeatAPI/awesome-3d-prompts": "awesome",
    "Allencake/tradingview-indicator-for-GPT-6.3-ASTRA": "finance",
    "RitOnchain/awesome-gpt-6.3-astra-trading": "awesome",
    "cheercheung/awesome-gpt-6-3-astra-guide-and-use-cases": "awesome",
    "Chaotic-Pendulum/Gensokyo-3D": "visual",
    "VR-Jobs/ChatGPT-6.3-Astra-1000-Video-Prompts": "awesome",
    "carpentry-liu/awesome-astra-3d": "awesome",
    "kiteretsu903/codex-please-stop-overdefending": "prompts",
    "Yhmx6/YHMX": "web",
    "chuplung/grokbot-x-astra": "prompts",
    "0xranjeet/gpt-6.3-astra-free-guide": "guides",
    "Freedragonlancer/AudioLib-Explorer": "prompts",
    "octopus7/AstraEffort": "visual",
    "STARMEXXX/rip-gpt-6.3-astra": "prompts",
    "51bodila/chatgpt-launch-video": "prompts",
    "cnych/awesome-gpt-6.3-astra": "awesome",
    "StarKnightt/storm-run": "games",
    "1251639747jm-ctrl/blockbench-cube-modeling": "prompts",
    "cktang88/3d-fps": "games",
    "fengyiqicoder/awesome-gpt-6.3-astra": "awesome",
    "BeatAPI/awesome-gpt-6-3-astra-prompts": "awesome",
    "Rimagination/3d-cover": "prompts",
    "yihui-dev/awesome-gpt-astra-6-3": "awesome",
    "JackChen-me/awesome-gpt-6.3-astra-games": "awesome",
    "JohnLavender474/Megaman-Maverick": "games",
    "MaidDev/astra-dot-soul": "prompts",
    "anstapnever/astra-animation-styles": "prompts",
    "ruihong1109-ctrl/DUT-Modeling": "visual",
    "Francis1998/multi-bot-agentic": "prompts",
    "Nerolithos/Disinfest_Inc.": "games",
    "coolbat/awesome-gpt-6-3-astra": "awesome",
    "elliotglazer/astra-6-3-math": "research",
    "keijiro/astra-char-motion": "visual",
    "orange90/awesome-code2video": "awesome",
    "yaolifeng0629/awesome-gpt-6.3-astra-prompts": "awesome",
    "md-exitcode0/astra-motion-rebuild": "visual",
    "Barty-Bart/gpt-6.3-astra-vs-fable-5.2-vs-gemini-4-neon": "research",
    "GoEnhanceAI/awesome-gpt-6.3-astra-videos": "awesome",
    "Phosphenq/astra-bloomberg-terminal": "finance",
    "Ru-hulu/EVO-RUA": "research",
    "fanmihua/gpt6-3d-modeling": "visual",
    "ishuagrawal/procedural-anime-duel": "visual",
    "tombelieber/sd-gundam-studio": "visual",
    "AltanEsmer/Video-Gen": "visual",
    "HLgangban/slay-the-singularity": "games",
    "JasChiang/vrm-portrait-fit": "prompts",
    "Vheissu/liarliar": "prompts",
    "ammosu/aurelia-isle-of-light": "games",
    "pagepop/awesome-gpt6.3-astra-prompts": "awesome",
    "tingfeng347/windart": "web",
    "zhengzhongqi66-art/gpt-instruct-gpt63": "prompts",
    "FallmanGone/thu-living-map": "visual",
    "Fangx-AI/fx-promo": "prompts",
    "Humanize-Math/Humanize-Anderson": "research",
    "MrXiaoM/Painter": "prompts",
    "VR-Jobs/GPT6.3Astra-AI-WenLv": "other",
    "asv3nd3r/fruit-blade": "games",
    "bebuu-998/snake-neural-net-arena": "research",
    "charles1boen/codex-gpt-6.3-astra-skills": "prompts",
    "sopersone/astra-quant-desk": "finance",
    "systoai-design/astra-animation": "prompts",
    "pharrowboy/BlenderHarness": "prompts",
    "Somiona/OpenVibeModel": "prompts",
    "MM-Speech/AudioGram": "research",
    "0xkaitou/opad": "other",
    "violet-go/mineral-peaks": "visual",
    "WhatDamon/Channel22-CreditsEX": "visual",
    "dhunganasaroj3/codex-astra-termux": "prompts",
    "J-x-Z/aether-chat": "web",
    "Fuji123-INIAD/quantitative-covering-densities": "research",
    "QuantumOfficial2025/Vice-6": "games",
    "MauererM/VacuPed": "other",
    "AidenRTRRgfdm/AstraPlay": "games",
    "Quantico-code/orbit": "prompts",
    "Sam1983Aing/elio-living-portfolio": "web",
}

# Repos that are only incidental / ecosystem mentions and should not headline the featured list.
NO_FEATURE = {
    "papersgpt/papersgpt-for-zotero", "Francis1998/nexus-llm-router",
    "edvardgrishin27/nativeprompt", "Francis1998/scholar-rag-agent",
    "Francis1998/agentic-career-search", "Francis1998/multi-bot-agentic",
    "sleeplesshan/dual-brain", "z-galaxy/zlink", "liyupi/vibefather",
    "51bodila/awesome-chatgpt-trading", "Freedragonlancer/AudioLib-Explorer",
}

AUTO_RULES = [
    ("awesome", re.compile(r"\bawesome\b|合集|精选|汇总|导航|collection|curated|list of|大全|清单|资源库|资料库|atlas", re.I)),
    ("finance", re.compile(r"trading|quant(?:itative)? (?:trading|strateg|desk|fin|research)|\bquant\b|量化|交易|tradingview|hedge fund|对冲|stock|股票|backtest|回测|\bportfolio\b", re.I)),
    ("games", re.compile(r"\bgame\b|gaming|roguelike|\bfps\b|\brpg\b|visual novel|视觉小说|platformer|塔防|音游|puzzle|解谜|mario|tetris|snake|贪吃蛇|godot|unity|unreal|libgdx|playable|可玩|arcade|shooter|射击|小游戏|冒险|惊悚|抽卡|战棋|自走棋|galgame|音ゲー|ゲーム|游戏", re.I)),
    ("visual", re.compile(r"blender|three\.?js|webgl|shader|renderer|渲染|建模|漫游|\bscene\b|场景|动画|animation|短片|film|video|视频|\bpv\b|视觉|canvas|creative coding|artwork|封面|cinematic|demoscene|特效|\bmotion\b|电影|全景|\bvr\b|光线追踪|raytrac|pixel|像素|音乐|music|音频|audio|\bdraw|svg|poster|海报|摄影|photo|reconstruct|\b3d\b|三维", re.I)),
    ("research", re.compile(r"paper|论文|math|数学|\blean\b|theorem|proof|证明|benchmark|基准|\beval\b|测评|research|audit|arxiv|algorithm|算法|scientific|dataset|实验|experiment|reasoning|推理|protocol|形式化|debate|评测|复测", re.I)),
    ("guides", re.compile(r"教程|tutorial|\bguide\b|指南|手册|用法|资讯|新闻|roundup|排行|对比|推荐|入门|how to|\blaunch\b|release|评测|\bnews\b|播客|价格|定价|pricing", re.I)),
    ("infra", re.compile(r"proxy|router|gateway|中转|网关|relay|provider|adapter|bridge|reverse|反代|openai[- ]compatible|兼容|中转站|镜像站|mcp server|\bcli for\b", re.I)),
    ("prompts", re.compile(r"skill|技能|prompt|提示词|\bmcp\b|\bcli\b|plugin|插件|extension|扩展|\bsdk\b|generator|生成器|agent|harness|workflow|工作流|template|模板|script|脚本|\btool|工具|assistant|助手|compiler|parser|\bkit\b|framework|框架|library|\bapi\b|vibe|sandbox", re.I)),
    ("web", re.compile(r"website|网站|landing|portfolio|主页|博客|blog|clone|克隆|复刻|dashboard|看板|\bapp\b|web app|平台|studio|editor|电商|商城|shop|chat|聊天|forum|社区|wiki|文档|resume|简历|日历|todo|官网", re.I)),
]


def classify(r: dict) -> str:
    name = r["full_name"]
    if name in MANUAL_CAT:
        return MANUAL_CAT[name]
    text = (r.get("description") or "") + " " + name.replace("/", " ").replace("-", " ").replace("_", " ")
    for key, rx in AUTO_RULES:
        if rx.search(text):
            return key
    return "other"


def short(desc: str, n: int = 150) -> str:
    d = " ".join((desc or "").split())
    d = d.replace("|", "\\|")
    if len(d) > n:
        d = d[: n - 1].rstrip() + "…"
    return d or "—"


def fmt_stars(n: int) -> str:
    if n >= 1000:
        return f"{n/1000:.1f}k"
    return str(n)


def badge_date(iso: str) -> str:
    return iso[:10] if iso else ""


def build() -> None:
    raw = json.loads((DATA / "projects_raw.json").read_text())
    signals = json.loads((DATA / "signals.json").read_text())

    # Duplicate-description farms (same copy-paste description across multiple
    # zero-star accounts) are treated as spam.
    desc_owners = collections.defaultdict(set)
    desc_max_stars = collections.defaultdict(int)
    for r in raw:
        d = " ".join((r.get("description") or "").split())
        if len(d) >= 20:
            desc_owners[d].add(r["full_name"].split("/")[0])
            desc_max_stars[d] = max(desc_max_stars[d], r.get("stars", 0))
    farm_descs = {
        d for d, owners in desc_owners.items()
        if len(owners) >= 2 and desc_max_stars[d] == 0
    }

    projects = []
    for r in raw:
        name = r["full_name"]
        sig = signals.get(name, {})
        meta_text = f"{r.get('description') or ''} {name} {' '.join(r.get('topics') or [])}"
        in_meta = bool(TOKEN_RE.search(meta_text))
        attr = bool(sig.get("explicit_attribution"))
        token_hits = int(sig.get("token_hits") or 0)
        created = r.get("created_at") or ""
        pushed = r.get("pushed_at") or ""
        norm_desc = " ".join((r.get("description") or "").split())
        spam = bool(SPAM_RE.search(f"{name} {r.get('description') or ''}")) or (
            norm_desc in farm_descs
        )

        astra_meta = bool(re.search(r"astra", meta_text, re.I))

        if spam:
            scope, listed, reason = "excluded", False, "spam_or_low_quality"
        elif attr:
            scope, listed, reason = "core", True, None
        elif in_meta and astra_meta:
            scope, listed, reason = "core", True, None
        elif in_meta:
            scope, listed, reason = "ecosystem", True, None
        else:
            scope, listed, reason = "mention", False, "incidental_mention"

        cat = classify(r) if listed else None
        projects.append({
            "full_name": name,
            "url": r["html_url"],
            "description": " ".join((r.get("description") or "").split()),
            "stars": r.get("stars", 0),
            "forks": r.get("forks", 0),
            "language": r.get("language") or "",
            "license": r.get("license"),
            "topics": r.get("topics") or [],
            "homepage": r.get("homepage") or "",
            "created_at": created,
            "updated_at": r.get("updated_at") or "",
            "pushed_at": pushed,
            "scope": scope,
            "listed": listed,
            "excluded_reason": reason,
            "category": cat,
            "group": CAT_META[cat][0] if cat else None,
            "explicit_attribution": attr,
            "attribution_samples": sig.get("attribution_spans", []),
            "token_hits": token_hits,
            "queries": r.get("queries", []),
        })

    projects.sort(key=lambda p: (-p["stars"], p["full_name"]))
    (DATA / "projects.json").write_text(json.dumps(projects, ensure_ascii=False, indent=2) + "\n")

    listed = [p for p in projects if p["listed"]]
    by_cat = collections.defaultdict(list)
    for p in listed:
        by_cat[p["category"]].append(p)
    for v in by_cat.values():
        v.sort(key=lambda p: (-p["stars"], p["full_name"]))

    # ---- stats ----
    created_days = collections.Counter(p["created_at"][:10] for p in listed if p["created_at"])
    langs = collections.Counter(p["language"] or "—" for p in listed)
    created_recent = [p for p in listed if p["created_at"] >= "2026-12-11"]
    stats = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "search_hits_total": len(projects),
        "listed_total": len(listed),
        "core_total": sum(p["scope"] == "core" for p in listed),
        "ecosystem_total": sum(p["scope"] == "ecosystem" for p in listed),
        "works_total": sum(p["group"] == "works" for p in listed),
        "resources_total": sum(p["group"] == "eco" for p in listed),
        "explicit_attribution_total": sum(p["explicit_attribution"] for p in listed),
        "created_since_release": len(created_recent),
        "total_stars": sum(p["stars"] for p in listed),
        "by_category": {k: len(by_cat.get(k, [])) for k, *_ in CATEGORIES},
        "top_languages": dict(langs.most_common(12)),
        "created_by_day": dict(sorted(created_days.items())[-12:]),
        "top_repos": [
            {"full_name": p["full_name"], "stars": p["stars"], "url": p["url"],
             "description": p["description"]}
            for p in listed[:15]
        ],
    }
    (DATA / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n")

    # ---- docs/ALL.md ----
    DOCS.mkdir(exist_ok=True)
    lines = [
        "# 完整索引 · All GPT-6.3 Astra Repositories",
        "",
        f"> 数据快照：{stats['generated_at'][:10]} · 共收录 **{len(listed)}** 个仓库"
        f"（搜索命中 {len(projects)}，其余见 `data/projects.json`）",
        "> 自动分类可能不完美，欢迎 PR 修正。",
        "",
        "## 目录",
        "",
    ]
    for key, group, emoji, zh, en in CATEGORIES:
        lines.append(f"- {emoji} [{zh}（{len(by_cat.get(key, []))}）](#{key})")
    lines.append("")
    for key, group, emoji, zh, en in CATEGORIES:
        rows = by_cat.get(key, [])
        lines += [f'<a id="{key}"></a>', "", f"## {emoji} {zh} · {en}（{len(rows)}）", ""]
        if not rows:
            lines += ["_暂无收录_", ""]
            continue
        lines += ["| 项目 | ⭐ | 语言 | 创建 | 说明 |", "| --- | ---: | --- | --- | --- |"]
        for p in rows:
            sig_mark = "✍️ " if p["explicit_attribution"] else ""
            lang = p["language"] or "—"
            lines.append(
                f"| {sig_mark}[{p['full_name']}]({p['url']}) | {p['stars']} | {lang} | "
                f"{p['created_at'][:10]} | {short(p['description'], 160)} |"
            )
        lines.append("")
    lines += [
        "---",
        "",
        "✍️ = README 中存在明确的 GPT-6.3 Astra 署名（made with / built by / 由…制作 等）。",
        "",
    ]
    (DOCS / "ALL.md").write_text("\n".join(lines))

    # ---- README.md ----
    featured_names = [
        "flowith-ai/awesome-gpt-6.3-astra",
        "momozi1996/awesome-gpt-6.3-astra-games",
        "w1379/Edinburgh-Through-the-Lens",
        "Chaotic-Pendulum/Gensokyo-3D",
        "elliotglazer/astra-6-3-math",
        "maxdeg0/awesome-astra-trading",
        "BeatAPI/awesome-3d-prompts",
        "cnych/awesome-gpt-6.3-astra",
        "VR-Jobs/ChatGPT-6.3-Astra-1000-Video-Prompts",
        "Frank-ZY-Dou/awesome-ai-3d-modeling-robotics",
        "Carm1ne6/quant-strategies",
        "Yhmx6/YHMX",
        "givemotion/givemotion",
        "cktang88/3d-fps",
        "carpentry-liu/awesome-astra-3d",
        "cheercheung/awesome-gpt-6-3-astra-guide-and-use-cases",
        "keijiro/astra-char-motion",
        "ruihong1109-ctrl/DUT-Modeling",
        "octopus7/AstraEffort",
        "Nerolithos/Disinfest_Inc.",
    ]
    by_name = {p["full_name"]: p for p in projects}
    featured = [by_name[n] for n in featured_names if n in by_name and by_name[n]["listed"]]

    readme = [
        "# Awesome GPT-6.3 Astra",
        "",
        "> 汇总 GitHub 上与 **OpenAI GPT-6.3 Astra / Astra 6.3** 相关的署名作品、项目与生态资源。",
        f"> 数据快照：**{stats['generated_at'][:10]}** · 收录 **{stats['listed_total']}** 个仓库"
        f"（GitHub 搜索命中 {stats['search_hits_total']} 个） · 持续更新",
        "",
        "本项目通过 GitHub Search API 自动采集（`astra6.3` / `gpt6.3astra` / `\"gpt-6.3 astra\"` / `\"astra 6.3\"` 等关键词，覆盖 name / description / readme），"
        "再对 README 做署名信号提取与分类。完整索引见 [docs/ALL.md](docs/ALL.md)，机器可读数据见 [data/projects.json](data/projects.json)。"
        "仅收藏、仅提及 GPT-6.3 Astra 的仓库保留在 `data/projects.json`（`listed: false`），不进入主列表。",
        "",
        "## 目录",
        "",
        "- [数据速览](#数据速览)",
        "- [精选推荐](#精选推荐)",
        "- [一、GPT-6.3 Astra 署名作品](#一署名作品)",
        "- [二、资源与生态](#二资源与生态)",
        "- [完整索引](#完整索引)",
        "- [采集方法](#采集方法)",
        "- [贡献](#贡献)",
        "",
        "## 数据速览",
        "",
        "| 指标 | 数值 |",
        "| --- | ---: |",
        f"| GitHub 搜索命中仓库 | {stats['search_hits_total']:,} |",
        f"| 本列表收录仓库 | {stats['listed_total']:,} |",
        f"| 署名作品（游戏 / 3D / 网站 / 研究 / 实验） | {stats['works_total']:,} |",
        f"| 资源与生态（合集 / 提示词 / 工具 / 网关 / 指南） | {stats['resources_total']:,} |",
        f"| README 明确署名 “made with GPT-6.3 Astra” 等 | {stats['explicit_attribution_total']:,} |",
        f"| 2026-12-11 之后新建 | {stats['created_since_release']:,} |",
        f"| 累计 Star | {stats['total_stars']:,} |",
        "",
        "**按天新建仓库数（近期）**：" + " · ".join(f"{d[5:]}：{n}" for d, n in stats["created_by_day"].items()),
        "",
        "**主要语言**：" + " · ".join(f"{k} {v}" for k, v in stats["top_languages"].items()),
        "",
        "## 精选推荐",
        "",
    ]
    for p in featured:
        readme.append(
            f"- **[`{p['full_name']}`]({p['url']})** ⭐ {p['stars']} — {short(p['description'], 140)}"
        )
    readme += [
        "",
        "## 一、署名作品",
        "",
        "> 使用 GPT-6.3 Astra 创作、生成或以 GPT-6.3 Astra 为主题的作品（游戏、3D/视觉、网站、研究等）。",
        "",
    ]

    top_n = {"games": 15, "visual": 18, "web": 12, "research": 15, "other": 12}

    def category_block(key: str, n: int) -> None:
        group, emoji, zh, en = CAT_META[key]
        rows = [p for p in by_cat.get(key, []) if p["full_name"] not in NO_FEATURE]
        shown = rows[:n]
        readme.extend([
            f"### {emoji} {zh} · {en}（{len(by_cat.get(key, []))}）",
            "",
        ])
        if not shown:
            readme.extend(["_暂无收录_", ""])
            return
        for p in shown:
            mark = " ✍️" if p["explicit_attribution"] else ""
            lang = f" · `{p['language']}`" if p["language"] else ""
            readme.append(
                f"- **[`{p['full_name']}`]({p['url']})** ⭐ {fmt_stars(p['stars'])}{lang}{mark} — {short(p['description'], 140)}"
            )
        if len(by_cat.get(key, [])) > len(shown):
            readme.append(f"- … 其余 {len(by_cat[key]) - len(shown)} 个见 [docs/ALL.md#{key}](docs/ALL.md#{key})")
        readme.append("")

    for key in ("games", "visual", "web", "research", "other"):
        category_block(key, top_n[key])

    readme += [
        "## 二、资源与生态",
        "",
        "> 围绕 GPT-6.3 Astra 的合集、提示词/技能、量化策略、网关插件与教程指南。",
        "",
    ]
    top_n_eco = {"awesome": 18, "prompts": 15, "finance": 10, "infra": 10, "guides": 10}
    for key in ("awesome", "prompts", "finance", "infra", "guides"):
        category_block(key, top_n_eco[key])

    readme += [
        "## 完整索引",
        "",
        f"- [docs/ALL.md](docs/ALL.md) — 全部 {stats['listed_total']} 个收录仓库，按分类表格列出",
        "- [data/projects.json](data/projects.json) — 全量机器可读数据（含搜索命中但未收录的仓库及原因）",
        "- [data/stats.json](data/stats.json) — 统计数据",
        "",
        "## 采集方法",
        "",
        "```bash",
        "# 1. 通过 GitHub Search API 采集候选仓库（gh CLI 需已登录）",
        "python3 tools/fetch_projects.py",
        "# 2. 抓取 README 并提取署名信号",
        "python3 tools/verify_readmes.py",
        "# 3. 生成 README / docs/ALL.md / data/*.json",
        "python3 tools/build.py",
        "```",
        "",
        "**收录口径**：",
        "",
        "1. 仓库名称、描述或 topics 中出现 `GPT-6.3 Astra` / `Astra 6.3` / `gpt6.3astra` 等字样；",
        "2. 或 README 中明确署名由 GPT-6.3 Astra 制作/生成（如 made with / built by / 由…制作）；",
        "3. 仅在 README 中顺带提及、并非以 GPT-6.3 Astra 为主题的仓库不收录（保留在 `data/projects.json` 并标记 `incidental_mention`）；",
        "4. 排除营销/垃圾内容（API 中转站、代充、虚拟卡、返利、越狱提示词等）。",
        "",
        "> 说明：GitHub Search API 的 `in:readme` 查询每个关键词最多返回 1000 条结果，因此实际相关仓库数量可能高于本快照。",
        "> 收录仅为社区作品导航，不代表对项目质量或安全性的背书；`✍️` 表示 README 中存在明确署名。",
        "",
        "## 贡献",
        "",
        "欢迎提交 Issue 或 PR 补充遗漏项目、修正分类或补充署名证据：请附上仓库链接与署名出处（README 行 / 截图）。"
        "如需批量更新，可修改 `tools/` 下的采集/分类脚本后重新生成数据。",
        "",
        "## License",
        "",
        "MIT",
        "",
        "---",
        "",
        "Generated with [Lyco](https://dev.lain42.top) (@lilyco42-bot).",
        "",
    ]
    (ROOT / "README.md").write_text("\n".join(readme))

    print("listed:", len(listed), "works:", stats["works_total"], "eco:", stats["resources_total"])
    print("by_category:", stats["by_category"])
    print("created_by_day:", stats["created_by_day"])


if __name__ == "__main__":
    build()
