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
            found.append({"repo":full,"name":it["name"],"cat":"自动发现",
                "zh":"自动发现收录："+(desc[:60] or "暂无说明，待人工审核"),
                "verdict":"收录","install":f"审查并装这个技能：https://github.com/{full}"})
            if len(found) >= 5:
                return found
    return found

def main():
    seed = json.loads((ROOT/"skills_seed.json").read_text(encoding="utf-8"))
    # 上一轮自动发现的条目存在 skills.json 里，合并回来持久化（workflow 不提交 seed 文件也能累积）
    prev = ROOT/"skills.json"
    if prev.exists():
        known0 = {x["repo"] for x in seed}
        for x in json.loads(prev.read_text(encoding="utf-8")).get("skills", []):
            if x["repo"] not in known0 and not any(b in x["repo"].lower() for b in BLOCK):
                seed.append({k: x[k] for k in ("repo","name","cat","zh","verdict","install")})
    new = discover({s["repo"] for s in seed})
    if new:
        seed = seed + new
        (ROOT/"skills_seed.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
        print("auto-discovered", len(new), [n["repo"] for n in new])
    today = datetime.date.today().isoformat()
    out, dead = [], 0
    for s in seed:
        item = dict(s)
        try:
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
        f"| {i+1} | [{s['name']}]({s['url']}) | {s['cat']} | {'⭐'+format(s['stars'],',') if s['stars'] is not None else '❌失效'} | {s['updated'] or '-'} | {s['verdict']} | {s['zh']} |"
        for i,s in enumerate(out))
    readme = f"""<div align="center">

![Muse 中文技能活源](banner.svg)

[![Stars](https://img.shields.io/github/stars/HOOERLAB/muse-zh-hub?style=flat-square&color=238636)](https://github.com/HOOERLAB/muse-zh-hub)
[![每日验活](https://img.shields.io/github/actions/workflow/status/HOOERLAB/muse-zh-hub/daily.yml?style=flat-square&label=每日验活&color=1f6feb)](https://github.com/HOOERLAB/muse-zh-hub/actions)
![收录](https://img.shields.io/badge/收录-{len(out)}_技能-8957e5?style=flat-square)
![存活](https://img.shields.io/badge/今日存活-{len(out)-dead}%2F{len(out)}-bf3989?style=flat-square)

**中文用户找 AI 技能的第一站** · 由 [HOOERLAB](https://github.com/HOOERLAB) 维护 · 今日验活 {today}

### 👉 [进入活目录](https://hooerlab.github.io/muse-zh-hub/)（搜索 / 分类 / 一键复制安装指令）

</div>

## 🚀 怎么装技能
把下表里技能的仓库链接发给你的 Muse，说一句「装这个技能」——它自己审查、自己装好，你只管用。
评级：**推荐**=实测可用 · **参考**=看需求 · **收录**=自动发现直接上榜 · **谨慎**=量大质杂逐个审查。

## 🏆 技能榜（按星数 · 每天自动更新）
| # | 技能 | 分类 | 星数 | 最近更新 | 评级 | 中文说明 |
|---|---|---|---|---|---|---|
{rows}

## 🚫 避坑名单
> - **邀请码导流型「技能大合集」**：仓库里只有 README+邀请码、没有真技能文件的，别装。
> - **接管网页会话型工具**（如 muse4ai 类）：有 Meta 条款与封号风险，主力号别碰。
> - **卖账号/卖额度的站**：与本源无关，风险自担。

## ⚡ HOOERLAB 三件套
| 📱 [zemo-lab](https://github.com/HOOERLAB/zemo-lab) | 🤖 [local-ai-guide](https://github.com/HOOERLAB/local-ai-guide) | 🧩 muse-zh-hub |
|---|---|---|
| 中文自签活源<br>SideStore/AltStore 软件源，每天验活 | 本地无审核 AI 指南<br>八章全球模型，每周更新 | 中文技能活源（本仓）<br>找技能、装技能、避坑 |

## 🌠 技能许愿池\n想要什么技能？[点这里许愿](https://github.com/HOOERLAB/muse-zh-hub/issues/new?template=wish.yml)，我们帮你找或收录平替。\n\n## 📮 投稿
发现好技能？开 Issue 附仓库链接+一句话说明，验活通过就收录。失效的技能连续 3 天验活不过自动下架。
"""
    (ROOT/"README.md").write_text(readme, encoding="utf-8")
    (ROOT/"daily").mkdir(exist_ok=True)
    (ROOT/"daily"/f"{today}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    # 每日情报日报（可直接复制发 X）
    new_today = [x for x in out if x["cat"] == "自动发现"][-5:]
    lines = [f"# ⚡ Muse 中文技能日报 · {today}", "",
             f"收录 {len(out)} 个技能 · 今日存活 {len(out)-dead}/{len(out)}", "",
             "## 🆕 最新收录"]
    lines += [f"- **{x['name']}** ⭐{x['stars']:,} — {x['zh'].replace('自动发现收录：','')} {x['url']}" if x['stars'] else f"- **{x['name']}** — {x['zh']}" for x in new_today]
    lines += ["", "## 🏆 星数前五"]
    lines += [f"{i+1}. **{x['name']}** ⭐{x['stars']:,}" for i,x in enumerate(out[:5]) if x['stars']]
    zh_authors = [x for x in out if any("一" <= c <= "鿿" for c in x["zh"]) and x["cat"] != "自动发现"][:5]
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
    print(today, len(out), "alive", len(out)-dead)
if __name__ == "__main__":
    main()
