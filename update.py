#!/usr/bin/env python3
"""muse-zh-hub 每日验活：查每个技能仓库的星数/更新时间/存活，生成 skills.json + README 表格 + 日报。"""
import json, os, time, urllib.request, urllib.error, datetime, pathlib
ROOT = pathlib.Path(__file__).parent
TZ8 = datetime.timezone(datetime.timedelta(hours=8))
def today8():
    """UTC+8 今天（与页脚 08:30 UTC+8 一致，不受 Actions UTC 日期影响）。"""
    return datetime.datetime.now(TZ8).date()
TOKEN = os.environ.get("GITHUB_TOKEN", "")
def api(repo):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}",
        headers={"Accept":"application/vnd.github+json","User-Agent":"muse-zh-hub",
                 **({"Authorization":f"Bearer {TOKEN}"} if TOKEN else {})})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 429) or attempt == 2: raise
            time.sleep(4 * (attempt + 1))
        except Exception:
            if attempt == 2: raise
            time.sleep(4 * (attempt + 1))
QUERIES = ["muse skill", "muse skills SKILL.md", "meta muse skill", "muse agent skill"]

# 人工中文映射：自动发现条目也走这里，明天自动跑不会冲回英文/自动发现
OVERRIDES = {'affaan-m/ECC': ('编程', '推荐', 'Agent性能优化系统：技能、本能、记忆、安全与研究优先开发，支持Claude Code、Codex、Cursor等'), 'Graphify-Labs/graphify': ('编程', '推荐', '把代码库、文档、SQL结构和PDF变成可查询知识图谱，本地解析、每条关系可解释'), 'JuliusBrussee/caveman': ('编程', '参考', '给编程Agent省token：更短的回答与工具输出，原文可恢复'), 'tt-a1i/archify': ('设计', '推荐', '把想法、计划或代码库做成交互图或一页答案，10种图型含架构诊断与PR讲解'), 'Nutlope/hallmark': ('设计', '参考', '反AI流水线味的设计技能，面向Claude Code、Cursor与Codex'), 'coreyhaines31/marketingskills': ('赚钱', '推荐', '营销技能包：转化优化、文案、SEO、数据分析与增长工程'), 'K-Dense-AI/scientific-agent-skills': ('学术', '推荐', '把Agent变成AI科学家：177个科研技能加100多个科学数据库，覆盖生物、化学、医学与药物发现'), 'Imbad0202/academic-research-skills': ('学术', '推荐', 'Claude Code学术研究流水线：研究→写作→审稿→修改→定稿'), 'hesreallyhim/awesome-claude-code': ('合集', '参考', 'Claude Code精选资源集：技能、Agent、状态栏、开发工具与插件'), 'sickn33/agentic-awesome-skills': ('合集', '谨慎', '4039+可复用Agent技能大合集，带本地目录与选择预览，量大、装前逐个审查'), 'microsoft/SkillOpt': ('进化', '推荐', '微软技能优化器：用轨迹编辑与验证门训练可复用的自然语言技能'), 'zhenbai123/GPT-code-video-skills': ('视频', '参考', 'GPT代码生成视频技能包，多模型多语言，含视频逆向取证、提示词反推与纯代码动画'), 'jasonbitsmith/muse-skills': ('合集', '参考', '300条Claude技能：每条一句话痛点加三步做法，点开就能用'), 'hashgraph-online/hol-guard': ('安全', '参考', 'Agent安全防护：拦截危险工具、密钥访问、提示注入与恶意包，官方称最多省70% token'), 'win4r/MuseAI-Skills': ('合集', '参考', 'muse.ai技能与运行环境非官方存档：68个技能、工作流与连接器清单'), 'leopard627/fire-your-seo-agency': ('赚钱', '参考', 'SEO/AEO/GEO审计优化技能，自动检查并优化站点在AI搜索中的可见度'), 'unbrowse-ai/unbrowse': ('搜索', '参考', '给Agent直连互联网：搜索、阅读并操作X、Reddit、YouTube等站点，零API费'), 'WenyuChiou/academic-writing-skills': ('学术', '参考', '论文稿件医生：一条命令处理docx/tex，支持Word修订痕迹安全回写，支持中英繁'), 'nyanshiba/muse-tan': ('搜索', '收录', 'Muse伙伴精选技能集，含免浏览器抓取X帖子串的连接器与技能'), 'LuoJiangYong/muse-video-skill': ('视频', '参考', 'AI视频虚拟剧组引擎：44个案例、16种导演DNA、131种电影技法，多角色评审与剪辑交接'), 'Pluviobyte/saas-growth-agents': ('赚钱', '收录', 'SaaS增长Agent包：新词雷达、关键词找站、竞品外链、目录提交与社媒分析'), 'sonlovinbot-team/Muse-animated-short-film': ('视频', '收录', 'Muse AI动画短片技能：从想法到MP4，含角色、剧本、关键帧、配音与剪辑'), 'lucaisgrowing/muse-switcher': ('工具', '参考', 'Meta Muse桌面客户端：多账号隔离切换、额度交接、加密同步与技能/MCP管理'), 'x-half/voice-clone-tts': ('语音', '收录', 'Muse语音克隆技能：用一小段参考音频克隆声音，需自备音频、不内置声音'), 'openclaw/clawhub': ('官方技能库', '参考', 'OpenClaw官方技能市场ClawHub')}
CAT_RULES = [
 ("视频", ["video","film","animation","movie","视频","短片","动画"]),
 ("语音", ["voice","tts","speech","audio","语音","配音"]),
 ("学术", ["academic","research","scientific","paper","论文","学术","科研"]),
 ("赚钱", ["marketing","seo","saas","growth","ugc","赚钱","营销","带货"]),
 ("设计", ["design","diagram","ui","ux","设计","图"]),
 ("安全", ["security","guard","firewall","安全","防护"]),
 ("搜索", ["search","scraping","crawl","browse","搜索","爬取"]),
 ("MCP", ["mcp"]),
 ("提示词", ["prompt","提示词"]),
 ("进化", ["optimizer","learning","evolution","进化","学习"]),
 ("合集", ["awesome","collection","skills","合集","精选"]),
 ("编程", ["code","coding","developer","编程","代码"]),
]
def classify(name, desc):
    text = (name + " " + (desc or "")).lower()
    for cat, kws in CAT_RULES:
        if any(k in text for k in kws):
            return cat
    return "工具"
def normalize(s):
    s = dict(s)
    if s["repo"] in OVERRIDES:
        s["cat"], s["verdict"], s["zh"] = OVERRIDES[s["repo"]]
    elif s.get("cat") == "自动发现" or (s.get("zh","").startswith("自动发现收录")):
        s["cat"] = classify(s.get("name",""), s.get("zh",""))
        s["zh"] = "⚠中文评测待补（自动发现）：先看原仓库说明，审查后再装"
        s.setdefault("verdict", "收录")
    if "�" in s.get("cat",""):
        s["cat"] = "官方技能库"
    if s["repo"] in TESTED_NOTES:
        s["tested"] = True
        s["tested_note"] = TESTED_NOTES[s["repo"]]
    return s

BLOCK = ["邀请码","invite code","破解","cracked","账号出售","额度出售","muse4ai","session bridge","网页会话","接管","代充","刷星","star for star","free credits","api key resale","卖号","低价额度"]
DISCOVER_DAILY_CAP = 3
DISCOVER_TOTAL_CAP = 150
DISCOVER_MIN_STARS = 300
def discover(known):
    """自动发现：门槛收紧后自动收录（星>=300、180天内有推送、描述>=20字、未归档非fork、黑名单过滤；每日上限3、总量上限150）。"""
    import urllib.parse
    if len(known) >= DISCOVER_TOTAL_CAP:
        return []
    found = []
    cutoff = (today8() - datetime.timedelta(days=180)).isoformat()
    for q in QUERIES:
        url = "https://api.github.com/search/repositories?q=" + urllib.parse.quote(q) + "&sort=stars&order=desc&per_page=15"
        req = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json","User-Agent":"muse-zh-hub",
            **({"Authorization":f"Bearer {TOKEN}"} if TOKEN else {})})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                items = json.load(r).get("items", [])
        except Exception:
            continue
        for it in items:
            full = it["full_name"]
            if full in known or it.get("fork") or it.get("archived") or it["stargazers_count"] < DISCOVER_MIN_STARS:
                continue
            desc = (it.get("description") or "").strip()
            if len(desc) < 20:
                continue
            if any(b in (full+desc).lower() for b in BLOCK):
                continue
            if it["pushed_at"][:10] < cutoff:
                continue
            known.add(full)
            found.append(normalize({"repo":full,"name":it["name"],"cat":classify(it["name"],desc),
                "zh":"⚠中文评测待补（自动发现）：先看原仓库说明，审查后再装",
                "verdict":"收录","install":f"审查并装这个技能：https://github.com/{full}"}))
            if len(found) >= DISCOVER_DAILY_CAP:
                return found
    return found


# ---- 第二批升级：套装 / 安全徽章 / 英文README / 每日卡 / 实测扩容 ----
HUB = "muse-zh-hub"
ASSISTANT = "Muse"
EN_FULL = False
TESTED_NOTES = {
 "obra/superpowers": "已实测：真装过验过（阿澈实测）",
 "masonmosen/muse-video-prompt-skill": "已实测：装机并用抽帧脚本验收过（阿澈实测）",
 "anthropics/skills": "2026-12-30实测：sparse拉取skills/成功，19个技能目录各有SKILL.md，19/19 frontmatter的name+description齐全，可按目录挑选安装",
 "coreyhaines31/marketingskills": "2026-12-30实测：sparse拉取skills/成功，53个SKILL.md的frontmatter name+description 53/53齐全，可按需单装（如copywriting）",
}
BUNDLES = [('🌱 新手三件套', '刚装好 AI 助手先装这套：官方标准打底、工作流立规矩、再给它装上眼睛。', [('anthropics/skills', 'skills', 'Anthropic 官方技能库，SKILL.md 标准源头，🧪已实测'), ('obra/superpowers', 'Superpowers', '需求分析/TDD/审查流程写代码，🧪已实测'), ('Panniantong/Agent-Reach', 'Agent-Reach', '给 Agent 装眼睛：读 X/Reddit/YouTube/小红书')]), ('💰 赚钱三件套', '想靠 AI 搞钱先装这套：营销打法、带货口播、搜索流量一条龙。', [('coreyhaines31/marketingskills', 'marketingskills', '营销技能包：转化/文案/SEO/数据分析，🧪已实测'), ('Frio99/muse-ugc-skills', 'Muse UGC Skills', 'AI UGC 带货口播全流程：脚本到成片'), ('leopard627/fire-your-seo-agency', 'fire-your-seo-agency', 'SEO/AEO/GEO 审计优化，让 AI 搜索找得到你')]), ('🎬 视频三件套', '做视频先装这套：提示词方法、爆款素材、成片流水线齐了。', [('masonmosen/muse-video-prompt-skill', 'Muse Video Prompt', '视频六段式提示词+长片拼接+抽帧验收，🧪已实测'), ('apimodels/muse-video-prompts', 'Muse Video Prompts', '204 条 X 上爆款视频提示词合集，挑一条改成你的题材'), ('sonlovinbot-team/Muse-animated-short-film', 'Muse-animated-short-film', 'AI 动画短片：从想法到 MP4，含剧本/关键帧/配音/剪辑')])]
def bundle_copy_text(title, items):
    lines = [f"请帮我逐个审查并安装这套技能（{title.split(' ',1)[1]}），装之前先看每个仓库的 SKILL.md 和脚本，有风险先告诉我，确认安全再装，装完汇报每个装了什么："]
    for i,(repo,name,why) in enumerate(items,1):
        lines.append(f"{i}. {name}：https://github.com/{repo}（{why}）")
    return "\n".join(lines)
def bundles_md():
    out = ["## 🎁 新手一键套装（复制整套发给你的" + ASSISTANT + "）", ""]
    for title, intro, items in BUNDLES:
        out += [f"### {title}", intro, ""]
        out += [f"- **{name}**（https://github.com/{repo}）— {why}" for repo,name,why in items]
        out += ["", "一键复制整套安装指令：", "```", bundle_copy_text(title, items), "```", ""]
    return "\n".join(out)
def api_path(path):
    req = urllib.request.Request("https://api.github.com" + path,
        headers={"Accept":"application/vnd.github+json","User-Agent":HUB,
                 **({"Authorization":f"Bearer {TOKEN}"} if TOKEN else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)
def security_from_tree(repo):
    """查仓库文件树：有无技能文件、是否带脚本。失败抛异常由调用方降级。"""
    d = api_path(f"/repos/{repo}/git/trees/HEAD?recursive=1")
    paths = [t["path"].lower() for t in d.get("tree", []) if t.get("type") == "blob"]
    skill_md = sum(1 for p in paths if p == "skill.md" or p.endswith("/skill.md"))
    script_exts = (".py",".sh",".bash",".zsh",".js",".mjs",".cjs",".ts",".rb",".pl",".php",".ps1",".bat",".cmd",".exe",".dll",".so",".dylib",".jar",".wasm")
    scripts = sum(1 for p in paths if p.endswith(script_exts) or p.rsplit("/",1)[-1] in ("makefile","dockerfile"))
    # 只认真 SKILL.md；skills/ 下任意文件不再冒充技能文件
    return {"has_skill_file": bool(skill_md),
            "skill_md_count": skill_md, "has_scripts": bool(scripts), "script_count": scripts,
            "tree_truncated": bool(d.get("truncated"))}
def sec_badge(s):
    sec = s.get("security") or {}
    parts = []
    if sec.get("has_skill_file") is True: parts.append("🛡有技能文件")
    elif sec.get("has_skill_file") is False: parts.append("🚫无技能文件")
    else: parts.append("❔技能文件未知")
    if sec.get("has_scripts") is True: parts.append(f"⚠带脚本{sec.get('script_count') or ''}")
    elif sec.get("has_scripts") is False: parts.append("✅无脚本")
    else: parts.append("❔脚本未知")
    parts.append("📜" + (sec.get("license") or "无许可证/未知"))
    if sec.get("archived"): parts.append("🗄已归档·不计存活")
    if sec.get("tree_truncated"): parts.append("🌲文件树截断·计数为下限")
    downgrade = []
    if sec.get("has_skill_file") is False: downgrade.append("无技能文件")
    if not sec.get("license"): downgrade.append("无许可证")
    if sec.get("archived"): downgrade.append("已归档")
    if downgrade: parts.append("⬇降级(" + "/".join(downgrade) + ")")
    if sec.get("updated_days") is not None: parts.append(f"🕐{sec['updated_days']}天前更新")
    return " · ".join(parts)
PITFALLS = [
 "邀请码导流型「技能大合集」只有README没有真技能文件的，别装。",
 "接管网页会话型工具（如muse4ai类）有条款与封号风险，主力号别碰。",
 "带脚本的技能装前先让AI审查脚本，尤其看它读不读密钥、往哪发请求。",
 "无许可证的仓库默认保留全部权利，商用前先确认授权。",
 "很久没更新又已归档的仓库，装了大概率没人修bug，优先选活跃的。",
]
def daily_card_svg(today, total, alive, tested_n, top):
    import html as _h
    rows = ""
    for i, x in enumerate(top[:3]):
        rows += f'<text x="80" y="{392+i*52}" font-size="30" fill="#e6edf3">{i+1}. {_h.escape(x["name"])}  ⭐{x["stars"]:,}</text>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
<rect width="1200" height="630" fill="#0a0418"/>
<rect width="1200" height="10" fill="#a855f7"/>
<text x="80" y="110" font-size="54" font-weight="bold" fill="#f5c542">⚡ {HUB} 技能日报</text>
<text x="80" y="168" font-size="30" fill="#b7a8d9">{today} · 中文技能活源 · 每天验活</text>
<text x="80" y="262" font-size="44" font-weight="bold" fill="#ffffff">收录 {total} 个 · 今日存活 {alive}/{total} · 🧪已实测 {tested_n} 个</text>
<text x="80" y="332" font-size="28" fill="#a78bfa">🏆 星数前三</text>
{rows}
<text x="80" y="580" font-size="28" fill="#b7a8d9">找技能，先来中文第一家 👉 https://hooerlab.github.io/{HUB}/</text>
</svg>'''

EN_TITLES = {'🌱 新手三件套': '🌱 Starter trio', '💰 赚钱三件套': '💰 Money-making trio', '🎬 视频三件套': '🎬 Video trio'}
EN_WHY = {'anthropics/skills': "Anthropic's official skill library, the SKILL.md standard source, 🧪tested", 'obra/superpowers': 'Requirements/TDD/review workflow for coding agents, 🧪tested', 'Panniantong/Agent-Reach': 'Give your agent eyes: read X/Reddit/YouTube/Xiaohongshu', 'coreyhaines31/marketingskills': 'Marketing skills: conversion, copywriting, SEO, analytics, 🧪tested', 'Frio99/muse-ugc-skills': 'AI UGC ad-video workflow: script to finished clip', 'leopard627/fire-your-seo-agency': 'SEO/AEO/GEO audit so AI search can find you', 'masonmosen/muse-video-prompt-skill': 'Six-part video prompts + long-form stitching + frame checks, 🧪tested', 'apimodels/muse-video-prompts': '204 viral video prompts from X, adapt one to your topic', 'sonlovinbot-team/Muse-animated-short-film': 'AI animated shorts: idea to MP4 with script/keyframes/voice/edit'}
def bundle_copy_text_en(title, items):
    lines = [f"Please review and install this skill bundle ({EN_TITLES.get(title,title)}) one by one. Check each repo's SKILL.md and scripts first, warn me about risks, install only when safe, and report what was installed:"]
    for i,(repo,name,why) in enumerate(items,1):
        lines.append(f"{i}. {name}: https://github.com/{repo} ({EN_WHY.get(repo,why)})")
    return "\n".join(lines)
def en_readme(today, total, alive, tested_n, out):
    bundle_lines = []
    for title, intro, items in BUNDLES:
        bundle_lines.append(f"### {EN_TITLES.get(title,title)}")
        bundle_lines += [f"- **{name}** (https://github.com/{repo}) — {EN_WHY.get(repo,why)}" for repo,name,why in items]
        bundle_lines += ["", "Copy-paste install prompt (send to your AI assistant):", "```", bundle_copy_text_en(title, items), "```", ""]
    bundles_en = "\n".join(bundle_lines)
    def en_badge(s):
        sec = s.get("security") or {}; parts = []
        parts.append("🛡skill file" if sec.get("has_skill_file") is True else "🚫no skill file" if sec.get("has_skill_file") is False else "❔skill file unknown")
        parts.append("📜" + (sec.get("license") or "no license/unknown"))
        if sec.get("archived"): parts.append("🗄archived·not counted alive")
        down = [x for x,cond in (("no skill file", sec.get("has_skill_file") is False), ("no license", not sec.get("license")), ("archived", bool(sec.get("archived")))) if cond]
        if down: parts.append("⬇downgraded(" + "/".join(down) + ")")
        return " · ".join(parts)
    all_rows = "\n".join(f"| {i+1} | [{s['name']}]({s['url']}){' 🧪tested' if s.get('tested') else ''} | {s['cat']} | {'⭐'+format(s['stars'],',') if s['stars'] is not None else '❌dead'} | {s['updated'] or '-'} | {s['verdict']} | {en_badge(s)} |" for i,s in enumerate(out))
    zh_pending = sum(1 for s in out if "中文评测待补" in (s.get("zh") or ""))
    is_muse = HUB == "muse-zh-hub"
    title = "Muse Skill Hub (Chinese)" if is_muse else "AI Skill Hub (Chinese, all platforms)"
    intro = ("The Muse zone of HOOERLAB: installable Muse skills with Chinese descriptions, verified alive every day. For all platforms (Claude Code / Codex / OpenClaw / MCP) and the Chinese domestic-agent channel, see the flagship hub [ai-zh-hub](https://github.com/HOOERLAB/ai-zh-hub)."
             if is_muse else
             "The flagship hub by [HOOERLAB](https://github.com/HOOERLAB): agent skills for **Claude Code / Codex / OpenClaw / MCP / prompts**, with Chinese descriptions, star counts, safety badges, and one-click install prompts. Using Muse only? See the Muse zone: [muse-zh-hub](https://github.com/HOOERLAB/muse-zh-hub).")
    domestic_en = "" if is_muse else """
## 🇨🇳 Domestic AI channel (all major Chinese agent platforms)
Skills here also work on Chinese agent platforms — filter by platform in the live catalog, each card has copy-paste prompts:
- **Installable (SKILL.md)**: Tencent WorkBuddy · Alibaba QwenWork · DeepSeek Harness · Kimi Agent · Coze · Zhipu AutoClaw/GLM
- **Agent-square (build-an-agent prompts)**: Doubao · Tencent Yuanbao · iFlytek Spark · MiniMax · StepFun
- **Shut down**: Baidu Wenxin agent platform (closed 2026-12-31) — not recommended
Note: the domestic-platform prompts in the live catalog are written in Chinese on purpose — paste them as-is into the Chinese platform; do not translate them first.
"""
    other = "ai-zh-hub" if is_muse else "muse-zh-hub"
    return f"""[中文](README.md) | **English**

# ⚡ {HUB} — {title}

{intro}
As of {today} (UTC+8): **{total} skills listed, {alive}/{total} alive today (archived repos are not counted as alive), {tested_n} hands-on tested (🧪), Chinese descriptions {total-zh_pending}/{total} ({zh_pending} pending review)**. Live catalog: https://hooerlab.github.io/{HUB}/

## 🚀 How to install a skill
Send the repo link to your AI assistant and say "install this skill" — it reviews and installs it for you.
Ratings: **推荐 (Recommended)** = hand-picked, install first · **参考 (Reference)** = depends on your needs · **收录 (Listed)** = auto-discovered, Chinese review pending · **谨慎 (Caution)** = huge mixed collections, review one by one. **🧪tested** means we actually installed/verified it ({tested_n} so far) — no fake badges.
Safety badges: 🛡has skill file / 🚫no skill file / ⚠ships scripts (review before installing) / ✅no scripts / 📜license / 🗄archived (not counted as alive) / ⬇downgraded (no skill file, no license, or archived). Unknown means the check could not run — we label it unknown instead of guessing.

## 🎁 Starter bundles (copy the whole set to your AI assistant)
{bundles_en}
## 🏆 Full ranked list ({total} skills, auto-updated daily; Chinese descriptions in [README.md](README.md))
| # | Skill | Category | Stars | Updated | Rating | Safety |
|---|---|---|---|---|---|---|
{all_rows}
{domestic_en}
## 🚫 Pitfalls
- Invite-code "skill collections" with only a README and no real skill files — skip them.
- Tools that hijack your web session (muse4ai-style) risk bans — keep them off your main account.
- Account/credit sellers are unrelated to this hub; use at your own risk.

## 🌠 Wishing pool & custom skills
Want a skill that does not exist yet? Leave a wish in the [wishing pool](https://github.com/HOOERLAB/{HUB}/issues/new?template=wish.yml) and we will find or list an alternative. Custom skill development: **¥99 per skill** — describe your needs in the wishing pool. Privacy: issues are public, never post phone numbers, passwords, or payment details.

## ⚡ HOOERLAB matrix
| 📱 [zemo-lab](https://github.com/HOOERLAB/zemo-lab) | 🤖 [local-ai-guide](https://github.com/HOOERLAB/local-ai-guide) | 🧩 [{other}](https://github.com/HOOERLAB/{other}) | 🧩 {HUB} (this repo) |
|---|---|---|---|
| Chinese sideloading source, verified daily | Local uncensored AI guide, updated weekly | {"All-platform flagship hub" if is_muse else "Muse zone: Muse-installable skills"} | {"Muse zone" if is_muse else "All-platform flagship hub"} |

## 📮 Submit a skill
Open an issue with the repo link and a one-line description. Skills returning 404 for 3 consecutive days are delisted automatically (dead_since tracked in skills.json; archived repos stay listed but are not counted as alive).

## 📄 License
MIT — see [LICENSE](LICENSE). Listed skills keep their own licenses.
"""

def infer_platforms(item):
    """平台推断细化：多标签。依据 repo/name/desc/zh/cat；无明确平台且有SKILL.md标通用，无技能文件标仅参考。"""
    text = " ".join(str(item.get(k) or "") for k in ("repo","name","desc","zh","cat")).lower()
    plats = []
    if "muse" in text: plats.append("Muse")
    if "claude" in text or "anthropic" in text: plats.append("Claude Code")
    if "codex" in text: plats.append("Codex")
    if "openclaw" in text or "clawhub" in text: plats.append("OpenClaw")
    if "cursor" in text: plats.append("Cursor")
    if "gemini" in text: plats.append("Gemini")
    if item.get("cat") == "MCP" or " mcp" in text or text.startswith("mcp"): plats.append("MCP")
    if item.get("cat") == "提示词" or "prompts.chat" in text: plats.append("提示词")
    if not plats:
        plats = ["SKILL.md通用"] if (item.get("security") or {}).get("has_skill_file") else ["未标注·仅参考"]
    return plats

def main(offline=False, discover_on=True):
    seed = json.loads((ROOT/"skills_seed.json").read_text(encoding="utf-8"))
    # 上一轮自动发现的条目存在 skills.json 里，合并回来持久化（workflow 不提交 seed 文件也能累积）
    prev = ROOT/"skills.json"
    prev_data = json.loads(prev.read_text(encoding="utf-8")) if prev.exists() else {}
    # 下架墓碑：404满3天已下架的仓库记在这里（随 skills.json 提交），seed 里残留也不会复活
    delisted = {x["repo"]: x for x in prev_data.get("delisted", [])}
    seed = [x for x in seed if x["repo"] not in delisted]
    if prev.exists():
        known0 = {x["repo"] for x in seed}
        for x in prev_data.get("skills", []):
            if x["repo"] not in known0 and x["repo"] not in delisted and not any(b in x["repo"].lower() for b in BLOCK):
                seed.append({k: x[k] for k in ("repo","name","cat","zh","verdict","install","tested","tested_note","security","dead_since") if k in x})
    seed = [normalize(s) for s in seed]
    new = [] if (offline or not discover_on) else discover({s["repo"] for s in seed})
    if new:
        seed = seed + new
        (ROOT/"skills_seed.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
        print("auto-discovered", len(new), [n["repo"] for n in new])
    today_d = today8(); today = today_d.isoformat()
    prev_map = {x["repo"]: x for x in prev_data.get("skills",[])}
    out, dead = [], 0
    for s in seed:
        item = dict(s)
        old = prev_map.get(s["repo"], {})
        prev_sec = dict(old.get("security") or s.get("security") or {})
        repo_data = None
        try:
            if offline:
                item.update(stars=old["stars"], updated=old["updated"], alive=old["alive"], url=old["url"], desc=old.get("desc",""), dead_since=old.get("dead_since"))
            else:
                repo_data = api(s["repo"])
                item.update(stars=repo_data["stargazers_count"], updated=repo_data["pushed_at"][:10],
                            alive=True, url=repo_data["html_url"], desc=repo_data.get("description") or "", dead_since=None)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                item.update(stars=None, updated=None, alive=False, url=f"https://github.com/{s['repo']}", desc="",
                            dead_since=(old.get("dead_since") or s.get("dead_since") or today))
                dead += 1
            elif old:  # 限流等暂时失败：保留上一版数据，不误判失效
                item.update(stars=old.get("stars"), updated=old.get("updated"), alive=old.get("alive", True),
                            url=old.get("url", f"https://github.com/{s['repo']}"), desc=old.get("desc",""), stale=True, dead_since=old.get("dead_since") or s.get("dead_since"))
            else:
                item.update(stars=None, updated=None, alive=False, url=f"https://github.com/{s['repo']}", desc="",
                            dead_since=(old.get("dead_since") or s.get("dead_since") or today))
                dead += 1
        except Exception:
            if old:
                item.update(stars=old.get("stars"), updated=old.get("updated"), alive=old.get("alive", True),
                            url=old.get("url", f"https://github.com/{s['repo']}"), desc=old.get("desc",""), stale=True, dead_since=old.get("dead_since") or s.get("dead_since"))
            else:
                item.update(stars=None, updated=None, alive=False, url=f"https://github.com/{s['repo']}", desc="",
                            dead_since=(old.get("dead_since") or s.get("dead_since") or today))
                dead += 1
        sec = {"has_skill_file": prev_sec.get("has_skill_file"), "skill_md_count": prev_sec.get("skill_md_count"),
               "has_scripts": prev_sec.get("has_scripts"), "script_count": prev_sec.get("script_count"),
               "license": prev_sec.get("license"), "archived": prev_sec.get("archived"),
               "updated_days": None, "checked": prev_sec.get("checked")}
        if repo_data is not None:
            lic = (repo_data.get("license") or {}).get("spdx_id")
            sec["license"] = lic if lic and lic != "NOASSERTION" else None  # 在线查到无许可证就如实标无，不沿用旧值
            sec["archived"] = bool(repo_data.get("archived"))
            sec["checked"] = today
        if item.get("updated"):
            try:
                sec["updated_days"] = max(0, (today_d - datetime.date.fromisoformat(item["updated"])).days)
            except Exception:
                sec["updated_days"] = None
        item["security"] = sec
        item["platforms"] = infer_platforms(item)
        item["platform"] = "/".join(item["platforms"])
        item.setdefault("name", s["repo"].split("/")[-1])
        out.append(item)
    # 第二阶段：文件树安全检查（限流/失败时保留上一版字段，未知如实标未知，不中断）
    if not offline:
        tree_ok = tree_fail = 0
        for item in out:
            if not item.get("alive"):
                continue
            try:
                item["security"].update(security_from_tree(item["repo"]))
                item["security"]["checked"] = today
                tree_ok += 1
            except Exception:
                tree_fail += 1
        print("security tree check ok", tree_ok, "degraded(kept previous/unknown)", tree_fail)
    for item in out:
        ds = item.get("dead_since")
        item["dead_days"] = max(1, (today_d - datetime.date.fromisoformat(ds)).days + 1) if ds else 0
    # 失效3天真下架：404连续>=3天移出榜单并记墓碑；归档保留但不计存活
    newly_delisted = [x for x in out if not x.get("alive") and x.get("dead_days", 0) >= 3]
    for x in newly_delisted:
        delisted[x["repo"]] = {"repo": x["repo"], "dead_since": x.get("dead_since"), "delisted_on": today}
    if newly_delisted:
        gone = {x["repo"] for x in newly_delisted}
        out = [x for x in out if x["repo"] not in gone]
        seed = [x for x in seed if x["repo"] not in gone]
        (ROOT/"skills_seed.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
        print("delisted after 3 dead days:", sorted(gone))
    out.sort(key=lambda x: -(x["stars"] or 0))
    if dead > len(out) // 2 and len(out) > 2:
        print("ABORT: 多数验活失败（疑似限流），保留上一版数据不覆盖"); return
    alive_n = sum(1 for x in out if x.get("alive") and not (x.get("security") or {}).get("archived"))
    zh_pending = sum(1 for x in out if "中文评测待补" in (x.get("zh") or ""))
    data = {"generated": today, "generated_tz": "UTC+8", "total": len(out), "alive": alive_n, "zh_pending": zh_pending, "delisted": sorted(delisted.values(), key=lambda x: x["repo"]), "skills": out}
    (ROOT/"skills.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",",":")), encoding="utf-8")
    tested_n = sum(1 for s in out if s.get("tested"))
    rows = "\n".join(
        f"| {i+1} | [{s['name']}]({s['url']}){' 🧪已实测' if s.get('tested') else ''} | {s['cat']} | {'⭐'+format(s['stars'],',') if s['stars'] is not None else '❌失效'} | {s['updated'] or '-'} | {s['verdict']} | {sec_badge(s)} | {s['zh']}{'（'+s['tested_note']+'）' if s.get('tested_note') else ''} |"
        for i,s in enumerate(out))
    readme = f"""**中文** | [English](README.en.md)

<div align="center">

![Muse 中文技能活源](banner.svg)

[![Stars](https://img.shields.io/github/stars/HOOERLAB/muse-zh-hub?style=flat-square&color=238636)](https://github.com/HOOERLAB/muse-zh-hub)
[![每日验活](https://img.shields.io/github/actions/workflow/status/HOOERLAB/muse-zh-hub/daily.yml?style=flat-square&label=每日验活&color=1f6feb)](https://github.com/HOOERLAB/muse-zh-hub/actions)
![收录](https://img.shields.io/badge/收录-{len(out)}_技能-8957e5?style=flat-square)
![存活](https://img.shields.io/badge/今日存活-{alive_n}%2F{len(out)}-bf3989?style=flat-square)

**Muse专区 · Muse可装技能 · 每天验活** · 由 [HOOERLAB](https://github.com/HOOERLAB) 维护 · 今日验活 {today}（UTC+8）· 中文说明 {len(out)-zh_pending}/{len(out)}（{zh_pending}个待补）

### 👉 [进入活目录](https://hooerlab.github.io/muse-zh-hub/)（搜索 / 分类 / 一键复制安装指令）

🌠 [技能许愿池](https://github.com/HOOERLAB/muse-zh-hub/issues/new?template=wish.yml) · 🎨 想要专属技能？99元/单定制，许愿池留言 · ⭐ 觉得有用点个 Star 支持一下 · 📰 [今日日报](https://github.com/HOOERLAB/muse-zh-hub/blob/main/daily/{today}.md) · 🏆 [技能周榜](https://github.com/HOOERLAB/muse-zh-hub/blob/main/weekly/{today_d.strftime("%Y-W%V")}.md)

</div>

## 🚀 怎么装技能
把下表里技能的仓库链接发给你的 Muse，说一句「装这个技能」——它自己审查、自己装好，你只管用。本仓是 Muse 专区，默认突出 Muse 相关与已实测技能；全平台技能去旗舰仓 [ai-zh-hub](https://github.com/HOOERLAB/ai-zh-hub)，🇨🇳 国产智能体频道（豆包/元宝/WorkBuddy/千问/DeepSeek/Kimi/Coze/智谱等12平台全覆盖）也在旗舰仓。
评级：**推荐**=人工精选、值得先装 · **参考**=看需求 · **收录**=自动发现已上榜、中文评测待补 · **谨慎**=量大质杂逐个审查。带 **🧪已实测** 标记的是我们真装过验过的（目前{tested_n}个），不造假。
安全徽章：🛡有技能文件（只认真 SKILL.md）/ 🚫无技能文件 / ⚠带脚本（装前先审查）/ ✅无脚本 / 📜许可证 / 🗄已归档（不计存活）/ ⬇降级（无技能文件/无许可证/已归档）/ 🕐最近更新天数；查不到的标「未知」，不编造。

{bundles_md()}

## 🏆 技能榜（按星数 · 每天自动更新）
| # | 技能 | 分类 | 星数 | 最近更新 | 评级 | 安全徽章 | 中文说明 |
|---|---|---|---|---|---|---|---|
{rows}

## 🚫 避坑名单
> - **邀请码导流型「技能大合集」**：仓库里只有 README+邀请码、没有真技能文件的，别装。
> - **接管网页会话型工具**（如 muse4ai 类）：有 Meta 条款与封号风险，主力号别碰。
> - **卖账号/卖额度的站**：与本源无关，风险自担。

## ⚡ HOOERLAB 活源矩阵
| 📱 [zemo-lab](https://github.com/HOOERLAB/zemo-lab) | 🤖 [local-ai-guide](https://github.com/HOOERLAB/local-ai-guide) | 🧩 [ai-zh-hub](https://github.com/HOOERLAB/ai-zh-hub) | 🧩 muse-zh-hub（本仓） |
|---|---|---|---|
| 中文自签活源<br>SideStore/AltStore 软件源，每天验活 | 本地无审核 AI 指南<br>八章全球模型，每周更新 | AI中文技能活源旗舰仓<br>Claude Code/Codex/OpenClaw/MCP通吃 | Muse专区 · Muse可装技能 · 每天验活 |

## 🌠 技能许愿池\n想要什么技能？[点这里许愿](https://github.com/HOOERLAB/muse-zh-hub/issues/new?template=wish.yml)，我们帮你找或收录平替。想要专属技能？**99元/单定制**，在许愿池留言写清需求。\n\n## 📮 投稿
发现好技能？开 Issue 附仓库链接+一句话说明，验活通过就收录。失效（404）连续 3 天自动下架（dead_since 在 skills.json 累计，下架记墓碑防复活）；已归档仓库保留在榜但不计存活并标降级。许愿/定制请勿在公开 Issue 里填手机号、密码、支付信息。

## 📄 License
MIT，见 [LICENSE](LICENSE)。榜内各技能保留其自身许可证。
"""
    (ROOT/"README.md").write_text(readme, encoding="utf-8")
    (ROOT/"README.en.md").write_text(en_readme(today, len(out), alive_n, tested_n, out), encoding="utf-8")
    (ROOT/"daily").mkdir(exist_ok=True)
    slim = {"generated": today, "generated_tz": "UTC+8", "total": len(out), "alive": alive_n,
            "tested": tested_n, "zh_pending": zh_pending,
            "top10": [{"repo": x["repo"], "name": x["name"], "stars": x["stars"]} for x in out[:10]],
            "new": [n["repo"] for n in new], "delisted": [x["repo"] for x in newly_delisted]}
    (ROOT/"daily"/f"{today}.json").write_text(json.dumps(slim, ensure_ascii=False, indent=1), encoding="utf-8")
    # 每日情报日报（可直接复制发 X）+ SVG 数据卡
    pitfall = PITFALLS[today_d.timetuple().tm_yday % len(PITFALLS)]
    if new:
        new_today = [x for x in out if x["repo"] in {n["repo"] for n in new}]
        new_label = "🆕 今日新增收录"
        new_x = f"今日新增 {len(new_today)} 个：" + "、".join(x["name"] for x in new_today[:3])
    else:
        new_today = sorted(out, key=lambda x: x.get("updated") or "", reverse=True)[:5]
        new_label = "🆕 近期更新（今日无新增收录）"
        new_x = "今日无新增收录，存量技能继续每天验活。"
    lines = [f"# ⚡ {'Muse' if HUB=='muse-zh-hub' else 'AI'} 中文技能日报 · {today}", "",
             f"收录 {len(out)} 个技能 · 今日存活 {alive_n}/{len(out)} · 🧪已实测 {tested_n} 个", "",
             f"![今日数据卡](card.svg)", "", f"## {new_label}"]
    lines += [f"- **{x['name']}** ⭐{x['stars']:,} — {x['zh']} {x['url']}" if x['stars'] else f"- **{x['name']}** — {x['zh']}" for x in new_today]
    lines += ["", "## 🏆 星数前五"]
    lines += [f"{i+1}. **{x['name']}** ⭐{x['stars']:,}" for i,x in enumerate(out[:5]) if x['stars']]
    zh_authors = [x for x in out if x.get("tested") or x["verdict"]=="推荐"][:5]
    lines += ["", "## 🇨🇳 中文精选"]
    lines += [f"- **{x['name']}** ⭐{x['stars']:,}" for x in zh_authors if x["stars"]]
    lines += ["", f"## 🚫 今日避坑提示", pitfall, "",
              f"👉 活目录 https://hooerlab.github.io/{HUB}/", "",
              "## 📋 X 短帖文案（复制即发，配图用同目录 card.svg）", "```",
              f"⚡ {'Muse' if HUB=='muse-zh-hub' else 'AI'} 中文技能日报 {today}",
              f"已收录 {len(out)} 个技能，今日验活存活 {alive_n}/{len(out)}，🧪已实测 {tested_n} 个。",
              new_x,
              f"🚫 避坑：{pitfall}",
              f"找技能，先来中文第一家 👉 https://hooerlab.github.io/{HUB}/", "```"]
    (ROOT/"daily"/f"{today}.md").write_text("\n".join(lines), encoding="utf-8")
    (ROOT/"daily"/"card.svg").write_text(daily_card_svg(today, len(out), alive_n, tested_n, out), encoding="utf-8")
    # 周榜（周日生成，也可手动跑）
    if today_d.weekday() == 6 or os.environ.get("FORCE_WEEKLY"):
        wk = today_d.strftime("%Y-W%V")
        hub_label = "Muse" if HUB == "muse-zh-hub" else "AI"
        wl = [f"# 🏆 {hub_label} 中文技能周榜 · {wk}", "", f"收录 {len(out)} · 存活 {alive_n}/{len(out)}（归档不计存活）· 🧪已实测 {tested_n} · 中文说明 {len(out)-zh_pending}/{len(out)}", "", "## 星数 TOP 10"]
        wl += [f"{i+1}. **{x['name']}** ⭐{x['stars']:,} · {x['cat']} · {x['verdict']}" for i,x in enumerate(out[:10]) if x['stars']]
        wl += ["", f"👉 https://hooerlab.github.io/{HUB}/"]
        (ROOT/"daily").mkdir(exist_ok=True)
        (ROOT/"daily"/f"weekly-{wk}.md").write_text("\n".join(wl), encoding="utf-8")
        (ROOT/"weekly").mkdir(exist_ok=True)
        (ROOT/"weekly"/f"{wk}.md").write_text("\n".join(wl), encoding="utf-8")
    print(today, len(out), "alive", alive_n, "zh_pending", zh_pending, "delisted_total", len(delisted))
if __name__ == "__main__":
    import sys; main(offline="--offline" in sys.argv, discover_on="--no-discover" not in sys.argv)
