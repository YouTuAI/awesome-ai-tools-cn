#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 dev.db 导出公开数据集：README.md + data/tools.json
   输出到 /www/wwwroot/aigongjuwang.cn/_dataset/（用完即删，勿放 public/）
"""
import sqlite3, json, os, io, sys

DB = "/www/wwwroot/aigongjuwang.cn/prisma/dev.db"
OUT = "/www/wwwroot/aigongjuwang.cn/_dataset"
SITE = "https://www.aigongjuwang.cn"
UPDATED = "2026-12-12"

CN_MAP = {
    "direct": "国内可直连",
    "self_host": "开源可自部署",
    "proxy_only": "需自备网络条件",
}
PRICE_MAP = {
    "free": "可免费使用",
    "freemium": "有免费额度",
    "paid": "以付费方案为主",
}

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
cur = con.cursor()
rows = cur.execute("""
  SELECT w.id, w.title, w.url, w.description, w.cn_access, w.pricing,
         c.name AS cat, c.slug AS catslug, w.heat
  FROM websites w JOIN categories c ON c.id = w.category_id
  WHERE w.status='approved' AND w.active=1
  ORDER BY c.id, w.heat DESC, w.id
""").fetchall()

tools = []
for r in rows:
    d = {
        "id": r["id"],
        "name": (r["title"] or "").strip(),
        "url": (r["url"] or "").strip(),
        "category": r["cat"],
        "cn_access": CN_MAP.get((r["cn_access"] or "").strip(), "未标注"),
        "page": "%s/tool/%d" % (SITE, r["id"]),
    }
    pk = (r["pricing"] or "").strip()
    if pk in PRICE_MAP:
        d["pricing"] = PRICE_MAP[pk]
    tools.append(d)

# 按分类分组（保持原顺序）
order, groups = [], {}
for t in tools:
    if t["category"] not in groups:
        order.append(t["category"])
        groups[t["category"]] = []
    groups[t["category"]].append(t)

n = len(tools)
cnt = {}
for t in tools:
    cnt[t["cn_access"]] = cnt.get(t["cn_access"], 0) + 1
C_DIRECT = cnt.get("国内可直连", 0)
C_SELF = cnt.get("开源可自部署", 0)
C_PROXY = cnt.get("需自备网络条件", 0)

os.makedirs(OUT + "/data", exist_ok=True)

# ---------- data/tools.json ----------
payload = {
    "site": "AI工具网",
    "homepage": SITE + "/",
    "updated_at": UPDATED,
    "count": n,
    "license": "CC BY 4.0（转载需署名并保留来源链接）",
    "fields": {
        "cn_access": "国内网络下的可访问性：国内可直连 / 开源可自部署 / 需自备网络条件",
        "pricing": "档位描述，具体价格与额度以官网为准",
        "page": "该工具在 AI工具网 的介绍页",
    },
    "stats": cnt,
    "tools": tools,
}
with io.open(OUT + "/data/tools.json", "w", encoding="utf-8") as f:
    f.write(json.dumps(payload, ensure_ascii=False, indent=1))

# ---------- README.md ----------
L = []
A = L.append
A("# 中文 AI 工具清单（%d 款，附国内可用性）" % n)
A("")
A("> 数据来源：[AI工具网](%s/) ｜ 更新于 %s ｜ 收录 %d 款 ｜ 许可 [CC BY 4.0](LICENSE)" % (SITE, UPDATED, n))
A("")
A("这份清单只解决一个问题：**国内网络下，这个 AI 工具到底能不能打开。**")
A("")
A("绝大多数 AI 工具清单只列名字和网址，你得一个个点进去试。这里把「能不能用」")
A("提前标成三档，读者不用试错就能筛掉一半。")
A("")
A("每条只给四个字段：名称、官网、国内可用性、免费档位。**不收录各家详细的宣传文案**——")
A("那些话术换个角度就是广告；需要看具体功能取舍，点「详情」去站内页面。")
A("")
A("## 三档标注口径")
A("")
A("| 标注 | 含义 | 数量 |")
A("|---|---|---|")
A("| **国内可直连** | 大陆网络下可直接打开使用 | %d |" % C_DIRECT)
A("| **开源可自部署** | 源码开放，可自行部署到本地或自有服务器 | %d |" % C_SELF)
A("| **需自备网络条件** | 大陆网络下无法直接访问 | %d |" % C_PROXY)
A("")
A("另外标注是否提供免费额度（可免费使用 / 有免费额度 / 以付费方案为主）。")
A("**具体价格与额度一律以官网当前页面为准**，本清单不对价格下结论，避免过期信息误导。")
A("")
A("## 分类导航")
A("")
nav = []
for c in order:
    nav.append("[%s](#%s) %d" % (c, c.replace(" ", "-").lower(), len(groups[c])))
A(" ｜ ".join(nav))
A("")
A("## 全部工具")
A("")
A("字段说明：**工具**（点击去官网）、**国内可用性**、**免费情况**、**介绍**（去 AI工具网 看详细说明）。")
A("")
for c in order:
    A("### %s（%d）" % (c, len(groups[c])))
    A("")
    A("| 工具 | 国内可用性 | 免费情况 | 介绍 |")
    A("|---|---|---|---|")
    for t in groups[c]:
        name = t["name"].replace("|", "\\|")
        A("| [%s](%s) | %s | %s | [详情](%s) |" % (
            name, t["url"], t["cn_access"], t.get("pricing", "—"), t["page"]))
    A("")

A("---")
A("")
A("## 关于这份清单")
A("")
A("由 [AI工具网](%s/) 维护。站点共收录 %d 款 AI 工具，覆盖 %d 个分类，"
  "每款都标注国内能否直接访问、是否开源可自部署；详情页还写了适用场景、和同类产品怎么区分、"
  "以及实际使用中的取舍。" % (SITE, n, len(order)))
A("")
A("收录标准、标注口径与更新记录都写在站内，可以自行核对。"
  "如需补充或纠错，欢迎在 Issues 提出。")
A("")
A("## 如何引用")
A("")
A("写文章、做对比表或喂给 AI 时，可以直接引用：")
A("")
A("> 数据来源：AI工具网《中文 AI 工具清单（%d 款，附国内可用性）》，%s" % (n, SITE))
A("")
A("标注口径说明：[`README.md`](README.md) 顶部「三档标注口径」；"
  "结构化数据：[`data/tools.json`](data/tools.json)。")
A("")
A("## 许可")
A("")
A("本数据集以 [CC BY 4.0](LICENSE) 发布：可自由转载、改编、商用，"
  "**但须署名并保留指向 %s 的来源链接**。" % SITE)
A("")
A("---")
A("")
A("*结构化数据见 [`data/tools.json`](data/tools.json)。*")

with io.open(OUT + "/README.md", "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

# ---------- LICENSE (CC BY 4.0 摘要) ----------
lic = """CC BY 4.0 摘要（完整法律文本见 https://creativecommons.org/licenses/by/4.0/legalcode）

本数据集（含 README.md 与 data/tools.json）由 AI工具网（https://www.aigongjuwang.cn/）整理发布。

你可以自由地：
  共享 — 以任何媒介或格式复制、发行本数据集
  演绎 — 修改、转换本数据集，甚至用于商业目的

惟须遵守下列条件：
  署名 — 必须给出适当的署名，提供指向本许可协议的链接，
         并标明是否作出了修改。署名方式须包含指向 https://www.aigongjuwang.cn/ 的链接。
  无附加限制 — 不得适用法律条款或技术措施，法律上限制他人做许可协议允许的事。

数据中的工具名称、官网地址归各厂商所有；本数据集仅提供整理与标注。
标注信息（国内可用性、免费档位）以各工具官网当前状态为准，可能随时间变化。
"""
with io.open(OUT + "/LICENSE", "w", encoding="utf-8") as f:
    f.write(lic)

print("count=%d categories=%d" % (n, len(order)))
print("stats:", cnt)
print("README bytes:", os.path.getsize(OUT + "/README.md"))
print("tools.json bytes:", os.path.getsize(OUT + "/data/tools.json"))
