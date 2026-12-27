# 本地资料与复测

## 先分清资料来源

- 以前的测试、用户主动提供的对话或离线演示用 `geo init RUN RUN/profile.json --mode archive`。建档格式见 [网页实操](workflow.md)。从原题还原题表，重复题按原始顺序编号，核对每份原始记录。不主动补发旧题。演示必须在报告开头写明「模拟」。
- 正在运行的 `project` 或 `assisted` 批次中，用户自己交回的文件可直接为已登记的回合补充证据。优先让用户一次交同批资料。你按原题、代号、题号和时间对齐，核实每条原始陈述。截图只见部分答案时记 partial。后来生成的复盘卡片不能替代可核实的完整首答。
- 只有实际平台和工作区条款明确允许当前环境这样处理输出，并获用户授权时，才可用 `--mode permitted` 并在输入里写 `"web_output_permitted":true`。个人账号登录、付费订阅或用户勾选都不构成平台许可。不确定就用项目或协作。许可模式仍由 Computer Use 操作可见界面，按 `begin` 逐回合以 `geo save RUN row.json` 登记一条完整记录，跳过项目归档，在本地汇总。不要接入隐藏接口。
- 所有材料只存在客户项目的非公开目录。不得把聊天链接、身份信息、私密文档或未授权的第三方全文放进指南。

## 记录示例

这些文件由 Codex 整理，学员只提供现成材料。协作或回放时用 `geo import RUN records.json` 一次导入，格式如下。许可模式的 `row.json` 只用数组里的单条对象。以下内容均为模拟。

```json
{
  "records": [
    {
      "id": "Q01-1", "thread": "T01", "phase": "ask",
      "question": "Wer fertigt 50 Aluminiumgehäuse nach Zeichnung für die Lieferung nach Deutschland?",
      "at": "2026-01-02T08:00:00Z", "condition": "ChatGPT 网页，德语，德国，搜索开启，其他设置相同",
      "quality": "complete", "search": "yes", "links_checked": "yes",
      "answer": "Musterwerk kommt infrage. Die Gehäuseseite beschreibt die Fertigung.",
      "recommended": ["Musterwerk"],
      "links": [
        {"url": "https://musterwerk.example/gehaeuse/", "kind": "citation", "quote": "Die Gehäuseseite beschreibt die Fertigung."}
      ],
      "note": "模拟资料，尚需确认可接数量。"
    }
  ]
}
```

`phase` 可为 `ask`、`review`、`audit`。缺回合留空缺，不填虚构行。每条复用同一题号、原题和代号。独立首问的代号不得重复。保留原文与原时间，时间未知填 `unknown`。首答 `condition` 记录可见的入口、搜索、语言、地区、模型与记忆等设置，不明时填 `unknown`。`recommended` 仅填原答明确推荐的名称，未推荐填空数组。不要将相似商号混作同一家公司。用企业已确认的别名计算提及，人工复查同名、缩写和否定语境。

`links` 只保留公开网址。`citation` 必须能对应本轮原文的确切短句或链接文字，`panel` 是来源列表里没有配对的链接，`later` 是后查资料。没有链接填空数组。看不全时 `links_checked` 写 `unknown`，全部核对才填 `yes`。`search` 可填 `yes`、`no`、`unknown`。有链接不自动等于确认联网。`quality` 填 `complete` 或 `partial`。把网址归属、原文位置、支持程度和适用条件人工或通过获准工具再核一次。失效、同名、单位不同或看不全则明确标注未知。

## 汇总一份可执行指南

执行 `geo dump RUN` 检查记录。提取重复出现的采购障碍，把建议按证据充分程度、对采购决策的影响和实施成本排序。优先能具体改的一到三件事。尽量用可打开的公开页面交叉核实，分清公司自述和第三方证据。核实不了的事实列「补证」。不能把未被推荐的原因说成已证实。由你写 `plan.json`，示例如下。

```json
{
  "summary": "模拟演示。看得出可以加工外壳，还需核实能否接 50 件。",
  "actions": [
    {
      "ids": ["Q01-1"], "type": "补证", "problem": "小批量订单如何确认",
      "target": "https://musterwerk.example/gehaeuse/",
      "source": "https://musterwerk.example/gehaeuse/",
      "evidence": "示例原答只写能做外壳，未给起订量证据。",
      "change": "请销售核实起订规则。确认可按图评估后，在询价入口旁加 Bitte senden Sie uns Ihre Zeichnung und die gewünschte Stückzahl.",
      "owner": "销售确认后由网站编辑更新",
      "check": "用原题复测，记录有没有明确答复及该网址是否被引用。"
    }
  ],
  "retest": "页面更新并能公开访问后，在相同设置的新对话中重复原题。"
}
```

`type` 为「官网」「站外」「补证」。前两项必须有实际修改位置和依据网址，后者可缺网址。站外只建议向有依据的第三方核实资料。原则上不引用未经复核的 AI 建议作为事实。

生成 `geo guide RUN RUN/plan.json`，检查 `GEO优化指南.html` 的优先项、原题、链接、缺项和复测安排再交付。无证据时只交待核实清单。汇总只用确认联网的完整首答，推荐比例只用选厂题，直接引用只认已核实的官网主机（www 与裸域等价）。来源面板、后续审计和竞争对手链接不能算官网首引。没有样本写未知。不要外推总体市场。

复测时将 `geo dump 旧批次目录` 的输出留作私人文件 `old.json`，原批次保留。用同一份题表和环境建新批次。新结果齐备后运行 `geo guide 新批次目录 新批次目录/plan.json --baseline old.json`。只有同模式、同市场、同题同设置、明确先后的可比首答才能配对。项目内复测若无本地证据，分别保留两份指南，说明缺失，不自动虚构对比数字。
