"""Offline, printable action guide from the run ledger and a reviewed action list."""

from __future__ import annotations

import html
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from checks import Obj, host, normalized, obj, require, string_list, text

CSS = """
:root{color:#1b2939;font:16px/1.65 system-ui,"PingFang SC","Microsoft Yahei",sans-serif}
body{margin:0;background:#f3f7fa}main{max-width:1080px;margin:28px auto;background:white;padding:40px 5%;overflow-wrap:anywhere}
header{border-top:5px solid #0566bf;padding-top:16px}h1,h2,h3,p{margin:0 0 12px}h1{font-size:clamp(25px,4vw,38px);line-height:1.24}h2{font-size:23px;margin-top:38px}
small,.note,footer{color:#506173}small{font-size:14px}a{color:#065ba9}b,.label{color:#005ba9}
strong{color:#136c5e}section,details{border-top:1px solid #d7e2ec;padding:16px 0}
summary{cursor:pointer;font-weight:600}.note{padding:12px 16px;background:#eff6fc;border-left:4px solid #1471be}
dl{display:grid;grid-template-columns:8em 1fr;gap:7px}dt{font-weight:650}dd{margin:0;white-space:pre-line}
table{border-collapse:collapse;width:100%}td,th{vertical-align:top;text-align:left;border-bottom:1px solid #dce5ed;padding:9px}
th{color:#075da9}tr{break-inside:avoid}.facts{padding:14px 0;display:flex;gap:24px;flex-wrap:wrap}.facts div{min-width:130px}
.facts b{display:block;font-size:26px}footer{margin-top:30px;font-size:14px}
@media(max-width:650px){main{margin:0;padding:20px 5%}dl{display:block}dd{margin-bottom:10px}tr,td,th{display:block;padding:4px 0;border:0}thead{display:none}tr{padding:10px 0;border-bottom:1px solid #dbe4ee}td:before{content:attr(data-title) "　";font-weight:650;color:#36516b}}
@media print{body{background:white}main{margin:0;padding:0}h2,h3,summary{break-after:avoid}section{break-inside:avoid}a{color:inherit}}
"""


def e(s: Any) -> str:
    return html.escape(str(s), quote=True)


def link(url: str) -> str:
    host(url)
    return f'<a href="{e(url)}" target="_blank" rel="noreferrer noopener">{e(url)}</a>'


def eligible(job: Obj) -> bool:
    a = job["turns"].get("ask", {})
    return bool(a.get("quality") == "complete" and a.get("search") == "yes" and a.get("answer"))


def metric(jobs: list[Obj]) -> dict[str, str]:
    complete = [j["turns"]["ask"] for j in jobs if eligible(j)]
    picks = [j["turns"]["ask"] for j in jobs if eligible(j) and j["kind"] == "supplier"]
    paired = [a for a in complete if a["cited_us"] or a["links_checked"] == "yes"]

    def rate(items: list[Obj], key: str) -> str:
        return f"{sum(bool(i[key]) for i in items)}/{len(items)}" if items else "未知"

    return {
        "确认联网的完整首答 / 计划": f"{len(complete)}/{len(jobs)}",
        "正文提及": rate(complete, "mention"),
        "明确推荐（选厂题）": rate(picks, "recommended_us"),
        "官网直接引用": rate(paired, "cited_us"),
    }


def compared(s: Obj, old: Obj) -> str:
    require(old["version"] == s["version"] and old["profile"] == s["profile"], "对比批次的企业、市场或口径不同")
    require(old["mode"] == s["mode"], "不同采集模式分开报告")
    left: list[Obj] = []
    right: list[Obj] = []
    for key, current in s["jobs"].items():
        prior = old["jobs"].get(key)
        if not prior or not eligible(prior) or not eligible(current):
            continue
        if (prior["question"], prior["kind"]) != (current["question"], current["kind"]):
            continue
        a = prior["turns"]["ask"]
        b = current["turns"]["ask"]
        if a["condition"] != b["condition"] or a["condition"] in ("unknown", "未知") or "unknown" in (a["at"], b["at"]):
            continue
        if datetime.fromisoformat(a["at"].replace("Z", "+00:00")) >= datetime.fromisoformat(
            b["at"].replace("Z", "+00:00")
        ):
            continue
        left.append(prior)
        right.append(current)
    if not left:
        return "<p>没有时间先后明确、题号与原题相同、设置可比的有效回答。请分开查看。</p>"
    a_stats, b_stats = metric(left), metric(right)
    return (
        "<p>可配对 "
        + str(len(left))
        + " 组。只对比同题、同轮次、同设置的首答，数字变化不能证明改页产生了效果。</p>"
        + "".join(f"<p>{e(k)}　{a_stats[k]} → {b_stats[k]}</p>" for k in a_stats)
    )


def row_for(key: str, job: Obj) -> str:
    a = job["turns"].get("ask", {})
    valid = eligible(job)
    pick = "不计选厂" if job["kind"] != "supplier" else "是" if a.get("recommended_us") else "否"
    cite = "是" if a.get("cited_us") else "否" if a.get("links_checked") == "yes" else "未知"
    state = job.get("stopped", "") or ("待回传" if a and not a.get("answer") else "未采样")
    if a.get("answer"):
        state = (
            "已联网"
            if valid
            else "仅部分"
            if a.get("quality") == "partial"
            else "未联网"
            if a.get("search") == "no"
            else "联网未确认"
        )
    observed = a.get("quality") == "complete"
    arr = [
        key,
        job["question"],
        state,
        "、".join(a.get("recommended", [])) or "未列明",
        pick if observed else "—",
        cite if observed else "—",
    ]
    return "<tr>" + "".join(f'<td data-title="{title}">{e(v)}</td>' for title, v in zip(COLUMNS, arr)) + "</tr>"


COLUMNS = ["编号", "原题", "首答", "原答明确推荐", "推荐我方", "引用官网"]


def proof(key: str, job: Obj) -> str:
    parts = [f"<details><summary>{e(key)}　{e(job['question'])}</summary>"]
    if job.get("stopped"):
        parts.append("<p>" + e(job["stopped"]) + "</p>")
    for k, t in zip(("ask", "review", "audit"), ("第一份回答", "回看原答", "提供官网后")):
        a = job["turns"].get(k, {})
        if not a.get("answer"):
            parts.append(f"<p>{t}　暂无回传材料</p>")
            continue
        parts.append(f"<p><b>{t}</b>　{e(a['at'])}　{e(a['condition'])}　{e(a['note'])}</p>")
        if not a["links"]:
            parts.append("<p>没有已登记的可定位链接。</p>")
        for source in a["links"]:
            typ = {"citation": "本轮明确引用", "panel": "来源面板，未配对", "later": "另外查到"}[source["kind"]]
            parts.append(f"<p>{typ}　{link(source['url'])}<br>{e(source['quote'])}</p>")
    return "".join(parts) + "</details>"


def actions(plan: Obj, jobs: Obj, domain: str) -> str:
    out: list[str] = []
    items = plan.get("actions", [])
    require(isinstance(items, list), "actions 需要数组")
    seen: set[tuple[str, str]] = set()
    for index, raw in enumerate(items, 1):
        item = obj(raw)
        keys = string_list(item.get("ids"), "ids")
        require(keys and all(k in jobs for k in keys), "建议必须回到已有的题号")
        kind = text(item, "type")
        require(kind in ("官网", "站外", "补证"), "type 选官网、站外或补证")
        issue = text(item, "problem")
        target = item.get("target", "")
        source = item.get("source", "")
        require(isinstance(target, str) and isinstance(source, str), "target 与 source 应为公开网址")
        if kind != "补证":
            require(target and source, "官网和站外改稿要写明目标与依据网址，尚无依据请改列补证")
            require((host(target) == domain) == (kind == "官网"), "请核实站内外归属")
        stamp = (normalized(issue), target)
        require(stamp not in seen, "相同页面的相同问题请合并题号")
        seen.add(stamp)
        rows = [
            ("对应问题", e("、".join(keys))),
            ("修改位置", link(target) if target else "待业务核实"),
            ("核实依据", e(text(item, "evidence")) + ("<br>" + link(source) if source else "")),
            ("建议与改稿", e(text(item, "change"))),
            ("负责人", e(text(item, "owner"))),
            ("怎样验收", e(text(item, "check"))),
        ]
        out.append(
            f"<section><h3><b>{index:02d}　{e(kind)}</b>　{e(issue)}</h3><dl>"
            + "".join("<dt>" + label + "</dt><dd>" + v + "</dd>" for label, v in rows)
            + "</dl></section>"
        )
    return "".join(out) or "<p>尚无已核实的建议。先核对材料和原始来源，再决定是否改页。</p>"


def build_report(state: Obj, plan: Obj, directory: Path, old: Obj | None = None) -> Path:
    p = state["profile"]
    jobs = obj(state["jobs"])
    stats = metric(list(jobs.values()))
    mode = {
        "project": "项目协作 · 用户交回资料",
        "assisted": "网页协作 · 用户交回资料",
        "permitted": "获准网页操作",
        "archive": "已有材料回放",
    }[state["mode"]]
    count = len(jobs)
    total = [
        sum(bool(j["turns"].get(stage, {}).get("answer")) for j in jobs.values())
        for stage in ("ask", "review", "audit")
    ]
    partial = (
        any(n < count for n in total)
        or not all(
            eligible(j) and all(j["turns"][phase].get("quality") == "complete" for phase in ("review", "audit"))
            for j in jobs.values()
        )
        or not plan.get("actions")
    )
    title = "GEO 优化指南" + (" · 部分资料" if partial else "")
    summary = plan.get("summary") or "当前只展示已经登记的材料。请按问题核实站内外证据，缺项保留未知。"
    buf = [
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'\">",
        f"<title>{e(p['brand'])} · {title}</title><style>{CSS}</style><body><main><header>",
        f"<small>{mode}　/　{e(p['market'])}　/　{e(p['language'])}</small><h1>{e(p['brand'])} · {title}</h1>",
        f'<p>{e(p["product"])}　{link(p["site"])}</p><p class="note">{e(summary)}</p></header>',
        '<div class="facts">',
        *(f"<div><b>{e(value)}</b>{e(label)}</div>" for label, value in stats.items()),
        "</div>",
        f"<p>计划 {count} 次。留存首答 {total[0]} 份，复盘 {total[1]} 份，提供官网后的审计 {total[2]} 份。</p>",
        "<p><small>只统计已确认联网且完整的首答。只用选厂题计算推荐比例。官网直接引用要求原答明确链接至目标主机，未能判断的引用不计入分母。业务询盘需另查销售记录。</small></p>",
        "<h2>优先解决哪些采购问题</h2>",
        actions(plan, jobs, p["domain"]),
        "<h2>每次提问得到了什么回答</h2><p>下表保留原始观察。未能确认联网的回答只作参考，单独列出。</p><table><thead><tr>",
        *(f"<th>{v}</th>" for v in COLUMNS),
        "</tr></thead><tbody>",
        *(row_for(k, j) for k, j in jobs.items()),
        "</tbody></table>",
        "<h2>复测安排</h2><p>",
        e(plan.get("retest") or "公开更新后，记录网址和日期。保持市场、语言和搜索设置一致，逐题另开对话问原题。"),
        "</p>",
    ]
    if old:
        buf.append(compared(state, old))
    buf += [
        "<h2>逐题查来源</h2>",
        *(proof(k, j) for k, j in jobs.items()),
        "<footer>这里记录了可观察的回答和证据。后查资料不说明平台内部的筛选过程。指南不代表已经改站、联系第三方或获得订单。</footer></main></body></html>",
    ]
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as stream:
        stream.write("".join(buf))
    dest = directory / "GEO优化指南.html"
    os.replace(stream.name, dest)
    return dest
