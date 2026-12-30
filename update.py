#!/usr/bin/env python3
"""muse-zh-hub 每日验活：查每个技能仓库的星数/更新时间/存活，生成 skills.json + README 表格 + 日报。"""
import json, os, time, urllib.request, datetime, pathlib
ROOT = pathlib.Path(__file__).parent
TOKEN = os.environ.get("GITHUB_TOKEN", "")
def api(repo):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}",
        headers={"Accept":"application/vnd.github+json","User-Agent":"muse-zh-hub",
                 **({"Authorization":f"Bearer {TOKEN}"} if TOKEN else {})})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:
            if attempt == 2: raise
            time.sleep(4 * (attempt + 1))
QUERIES = ["muse skill", "claude code skill", "openclaw skill", "codex skill", "agent skills SKILL.md", "gemini cli skill", "mcp server", "awesome mcp"]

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
        s["zh"] = "新收录技能，中文评测待补：先看原仓库说明，审查后再装"
        s.setdefault("verdict", "收录")
    if "�" in s.get("cat",""):
        s["cat"] = "官方技能库"
    return s

BLOCK = ["邀请码","invite code","破解","cracked","账号出售","额度出售","muse4ai","session bridge","网页会话","接管"]
def discover(known):
    """自动发现：搜 GitHub 新技能仓库，过滤后自动收录（直接收录）。"""
    import urllib.parse
    found = []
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
            if full in known or it.get("fork") or it["stargazers_count"] < 80:
                continue
            desc = (it.get("description") or "")
            if any(b in (full+desc).lower() for b in BLOCK):
                continue
            if it["pushed_at"][:10] < "2026-01-01":
                continue
            known.add(full)
            found.append(normalize({"repo":full,"name":it["name"],"cat":classify(it["name"],desc),
                "zh":"新收录技能，中文评测待补：先看原仓库说明，审查后再装",
                "verdict":"收录","install":f"审查并装这个技能：https://github.com/{full}"}))
            if len(found) >= 5:
                return found
    return found

def main(offline=False):
    seed = json.loads((ROOT/"skills_seed.json").read_text(encoding="utf-8"))
    # 上一轮自动发现的条目存在 skills.json 里，合并回来持久化（workflow 不提交 seed 文件也能累积）
    prev = ROOT/"skills.json"
    if prev.exists():
        known0 = {x["repo"] for x in seed}
        for x in json.loads(prev.read_text(encoding="utf-8")).get("skills", []):
            if x["repo"] not in known0 and not any(b in x["repo"].lower() for b in BLOCK):
                seed.append({k: x[k] for k in ("repo","name","cat","zh","verdict","install","tested") if k in x})
    seed = [normalize(s) for s in seed]
    new = [] if offline else discover({s["repo"] for s in seed})
    if new:
        seed = seed + new
        (ROOT/"skills_seed.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
        print("auto-discovered", len(new), [n["repo"] for n in new])
    today = datetime.date.today().isoformat()
    out, dead = [], 0
    for s in seed:
        item = dict(s)
        try:
            if offline:
                prev_map = {x["repo"]: x for x in json.loads(prev.read_text(encoding="utf-8")).get("skills",[])} if prev.exists() else {}
                old = prev_map[s["repo"]]
                item.update(stars=old["stars"], updated=old["updated"], alive=old["alive"], url=old["url"], desc=old.get("desc",""))
            else:
                d = api(s["repo"])
                item.update(stars=d["stargazers_count"], updated=d["pushed_at"][:10],
                            alive=True, url=d["html_url"], desc=d.get("description") or "")
        except Exception as e:
            item.update(stars=None, updated=None, alive=False, url=f"https://github.com/{s['repo']}", desc="")
            dead += 1
        r = s["repo"].lower()
        item["platform"] = ("Claude Code" if "claude" in r or "anthropic" in r
                            else "OpenClaw" if "openclaw" in r or "clawhub" in r
                            else "MCP" if s["cat"] == "MCP" else "全平台")
        item.setdefault("name", s["repo"].split("/")[-1])
        out.append(item)
    out.sort(key=lambda x: -(x["stars"] or 0))
    if dead > len(out) // 2:
        print("ABORT: 多数验活失败（疑似限流），保留上一版数据不覆盖"); return
    data = {"generated": today, "total": len(out), "alive": len(out)-dead, "skills": out}
    (ROOT/"skills.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",",":")), encoding="utf-8")
    rows = "\n".join(
        f"| {i+1} | [{s['name']}]({s['url']}){' 🧪已实测' if s.get('tested') else ''} | {s['cat']} | {'⭐'+format(s['stars'],',') if s['stars'] is not None else '❌失效'} | {s['updated'] or '-'} | {s['verdict']} | {s['zh']} |"
        for i,s in enumerate(out))
    readme = f"""<div align="center">

![Muse 中文技能活源](banner.svg)

[![Stars](https://img.shields.io/github/stars/HOOERLAB/muse-zh-hub?style=flat-square&color=238636)](https://github.com/HOOERLAB/muse-zh-hub)
[![每日验活](https://img.shields.io/github/actions/workflow/status/HOOERLAB/muse-zh-hub/daily.yml?style=flat-square&label=每日验活&color=1f6feb)](https://github.com/HOOERLAB/muse-zh-hub/actions)
![收录](https://img.shields.io/badge/收录-{len(out)}_技能-8957e5?style=flat-square)
![存活](https://img.shields.io/badge/今日存活-{len(out)-dead}%2F{len(out)}-bf3989?style=flat-square)

**Muse专区 · Muse可装技能 · 每天验活** · 由 [HOOERLAB](https://github.com/HOOERLAB) 维护 · 今日验活 {today}

### 👉 [进入活目录](https://hooerlab.github.io/muse-zh-hub/)（搜索 / 分类 / 一键复制安装指令）

🌠 [技能许愿池](https://github.com/HOOERLAB/muse-zh-hub/issues/new?template=wish.yml) · 🎨 想要专属技能？99元/单定制，许愿池留言 · ⭐ 觉得有用点个 Star 支持一下 · 📰 [今日日报](https://github.com/HOOERLAB/muse-zh-hub/blob/main/daily/{today}.md) · 🏆 [技能周榜](https://github.com/HOOERLAB/muse-zh-hub/blob/main/weekly/2026-W53.md)

</div>

## 🚀 怎么装技能
把下表里技能的仓库链接发给你的 Muse，说一句「装这个技能」——它自己审查、自己装好，你只管用。本仓是 Muse 专区，默认突出 Muse 相关与已实测技能；全平台技能去旗舰仓 [ai-zh-hub](https://github.com/HOOERLAB/ai-zh-hub)。
评级：**推荐**=人工精选、值得先装 · **参考**=看需求 · **收录**=自动发现已上榜、中文评测待补 · **谨慎**=量大质杂逐个审查。带 **🧪已实测** 标记的是我们真装过验过的（目前2个），不造假。

## 🏆 技能榜（按星数 · 每天自动更新）
| # | 技能 | 分类 | 星数 | 最近更新 | 评级 | 中文说明 |
|---|---|---|---|---|---|---|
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
发现好技能？开 Issue 附仓库链接+一句话说明，验活通过就收录。失效的技能连续 3 天验活不过自动下架。
"""
    (ROOT/"README.md").write_text(readme, encoding="utf-8")
    (ROOT/"daily").mkdir(exist_ok=True)
    (ROOT/"daily"/f"{today}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    # 每日情报日报（可直接复制发 X）
    new_today = [x for x in out if x["repo"] in {n["repo"] for n in new}] or out[-5:]
    lines = [f"# ⚡ Muse 中文技能日报 · {today}", "",
             f"收录 {len(out)} 个技能 · 今日存活 {len(out)-dead}/{len(out)}", "",
             "## 🆕 最新收录"]
    lines += [f"- **{x['name']}** ⭐{x['stars']:,} — {x['zh']} {x['url']}" if x['stars'] else f"- **{x['name']}** — {x['zh']}" for x in new_today]
    lines += ["", "## 🏆 星数前五"]
    lines += [f"{i+1}. **{x['name']}** ⭐{x['stars']:,}" for i,x in enumerate(out[:5]) if x['stars']]
    zh_authors = [x for x in out if x.get("tested") or x["verdict"]=="推荐"][:5]
    lines += ["", "## 🇨🇳 中文精选"]
    lines += [f"- **{x['name']}** ⭐{x['stars']:,}" for x in zh_authors if x["stars"]]
    lines += ["", "👉 活目录 https://hooerlab.github.io/muse-zh-hub/", "",
              "## 📋 X 推广文案（复制即发）", "```",
              f"⚡ Muse 中文技能日报 {today}",
              f"已收录 {len(out)} 个技能，今日存活 {len(out)-dead}/{len(out)}，新技能自动发现中。",
              "找技能，先来中文第一家 👉 https://hooerlab.github.io/muse-zh-hub/", "```"]
    (ROOT/"daily"/f"{today}.md").write_text("\n".join(lines), encoding="utf-8")
    # 周榜（周日生成，也可手动跑）
    import datetime as _dt
    if _dt.date.today().weekday() == 6 or os.environ.get("FORCE_WEEKLY"):
        wk = _dt.date.today().strftime("%Y-W%V")
        wl = [f"# 🏆 Muse 中文技能周榜 · {wk}", "", f"收录 {len(out)} · 存活 {len(out)-dead}", "", "## 星数 TOP 10"]
        wl += [f"{i+1}. **{x['name']}** ⭐{x['stars']:,} · {x['cat']} · {x['verdict']}" for i,x in enumerate(out[:10]) if x['stars']]
        wl += ["", "👉 https://hooerlab.github.io/muse-zh-hub/"]
        (ROOT/"daily").mkdir(exist_ok=True)
        (ROOT/"daily"/f"weekly-{wk}.md").write_text("\n".join(wl), encoding="utf-8")
        (ROOT/"weekly").mkdir(exist_ok=True)
        (ROOT/"weekly"/f"{wk}.md").write_text("\n".join(wl), encoding="utf-8")
    print(today, len(out), "alive", len(out)-dead)
if __name__ == "__main__":
    import sys; main(offline="--offline" in sys.argv)
