# Codex 网页实操与进度命令

## 一次建档

使用 Python 3.11 或以上版本及标准库。下文的 `geo` 代表 `python3 "<本技能目录>/scripts/geo.py"`。`RUN` 代表客户项目里新的 `GEO/日期-市场-批次` 私人目录，不要放在公开网站或 Git 仓库的已跟踪目录里。应用实际路径并正确引用。每个批次只让一个操作者控制。命令由 Codex 执行。

在该目录保存 UTF-8 的 `profile.json`。以下是格式示例，真实运行时换掉全部示例信息。重复时 `repeat` 是包括第一次在内的次数。

```json
{
  "brand": "Musterwerk",
  "aliases": ["Musterwerk GmbH"],
  "site": "https://musterwerk.example/",
  "product": "CNC 铝制外壳定制加工",
  "market": "德国",
  "language": "德语",
  "questions": [
    {"kind": "supplier", "text": "Wer fertigt 50 Aluminiumgehäuse nach Zeichnung für die Lieferung nach Deutschland?", "repeat": 1},
    {"kind": "research", "text": "Wie lässt sich die Maßhaltigkeit zweier Passbohrungen nachweisen?"}
  ]
}
```

```text
geo init RUN RUN/profile.json --mode project
geo status RUN
geo begin RUN
```

`init` 只执行一次。第一次正常执行时无需等用户确认每道题。`begin` 会先锁定本次操作。只在返回新动作时执行一次。`confirm` 后继续 `begin`，直到完成或遇到本人必须处理的事。网络延迟请等待界面生成完成，禁止连续提交。

## 对话追踪

- 复用同一个登录环境，打开本批专用的新标签页。不要在用户其他历史会话里发消息。先确认普通 ChatGPT 空白对话，避开临时聊天、自定义 GPT、已有项目和共享环境。普通新会话仍可能受记忆、所在地等影响，说明观察限制，不擅自改账号设置。
- 对每个题号保留一个唯一的本地代号如 `T01`。首问发出后，一旦地址栏出现本次 /c/ 对话地址就立即执行 `geo bind RUN Q01-1 T01 实际私人对话网址`，汇总用 `geo bind RUN ALL T06 实际私人对话网址`。即使回答还在生成也先登记位置。恢复时优先打开返回的 `private_url`，移动到项目后地址变化可用相同对话编号再次登记。不能取得地址或地址格式不同就用私人对照表记录定位信息和设置，先查当前标签或历史记录，无法确认时请用户定位该题。只留该题的正常 ChatGPT 地址，去掉查询参数，不存认证数据，不创建分享链接，不抄录输出。每次回到同一对话要核对网址和第一条用户问题，重复题也要核对独立网址。不能把同一个真实对话登记为两个代号。只保存浏览器临时标签号会导致浏览器重启后无法恢复。
- 页面上确有搜索过程、联网提示等证据才标 `yes`，明确未搜索标 `no`，其他 `unknown`。不要把模型生成的链接当成已联网的保证。不要让生成未完成的截断答案进入完整统计。
- 不操作与任务无关的用户文件、项目或外部链接。任何登录、身份校验、账户授权都交用户在原页面处理。若平台或工作区不允许某动作，由本人完成该动作。询问仅针对眼前缺失的一步。

## 按动作执行

下列题号和代号只是示例。`send` 是要发的完整文本，`verify_first` 只供核对。不要把两者拼接，更不要把整个进度 JSON 发出去。

1. `new_chat` 在项目外开普通新对话。可用时选工具菜单里的「搜索网页」，原样发 `send`。完成后执行 `geo confirm RUN Q01-1 ask T01 --search yes`。以实际联网情况替换 yes。首答未联网仍可复盘，单列观察限制。
2. `same_chat` 打开返回的 `thread` 所对应的真实对话。核对原题和上一轮，原样发 `send`，等完成。对应 `geo confirm RUN Q01-1 review T01` 或 `geo confirm RUN Q01-1 audit T01`。每次只做当前步骤。
3. `move_save` 首次收到该动作时，在侧栏新建与返回的 `project` 完全同名、未共享的私人项目。不要提前建在有客户资料或历史对话的项目内。核实本题网址，打开该对话菜单「移至项目」，选本批项目。然后在项目内打开此对话，找到带有本题编号的最后一条完整审计回复，在消息菜单选「添加到项目来源」或同义入口。确认新增的来源可见后才运行 `geo confirm RUN Q01-1 file T01 --project 实际项目名`。每题只存一份。移动过的对话不重复移动。
4. `new_project_chat` 在本批项目里另开汇总对话，发送 `send`。核对它使用了哪些编号、是否有缺漏或原答无法还原。`geo confirm RUN ALL summary T06 --project 实际项目名 --result complete`。有缺项、回答截断、只见转述或不能核实时选 `partial`。保留这次汇总的私人入口。`open_native_guide` 表示汇总对话已登记，交付项目位置和实际状态即可。不要再重跑。
5. `open_local_guide` 表示本地文件已生成。按批次目录内的文件名打开核验。
6. `synthesize` 查 `coverage`，进入 [本地资料与复测](evidence.md)。如果无可用原始材料，明确缺项并给出下一步。不要生成看似已有审计结论的空报告。

## 操作受阻时

| 情形 | 操作 |
|---|---|
| 单题卡住 | `geo defer RUN Q01-1 ask "本题还在生成"`。继续 `begin` 处理同一轮其他题。`needs_user` 时先自己复查等待项，能完成就自行恢复。 |
| 本人要接手 | 在已 `begin` 的当前步骤执行 `geo handoff RUN`，只在需要手动操作时给用户该文件。指明具体一处按钮和恢复口令。此前若已暂缓，先 `geo resume RUN Q01-1`。 |
| 登录过期、频率限制 | 全局暂停。按实际提示告诉用户登录或等待，不切换账号重试。用户处理后 `geo status RUN`。 |
| `inspect_before_retry` | 先检查原对话、发送状态、项目来源或已有指南。已操作则等待后登记。经核实未操作才执行 `geo unsent RUN Q01-1 review "确认输入框未发送"`，再 `begin`。确实无法继续且不再重试时 `geo stop RUN Q01-1 review "实际原因"` 并单列缺口。 |
| 没有项目、无移动或保存入口 | 先让用户核实是否能手动完成。确认无法使用时，未执行的动作先 `unsent`，已部分完成的操作保留并记录。清理当前待确认状态后 `geo assist RUN` 切换协作，保留全部原对话。卡在已发出的汇总且确定失败可 `geo stop RUN ALL summary "实际原因"`。切换后仅收本批资料。 |
| 完全没有 Computer Use | 首次用 `--mode assisted`。照常自动拟题、管理顺序。每次 `begin` 后 `handoff` 给出当前发送文本。用户可集中交回本批问答、截图或文件，未登记网页操作的既有材料用独立 archive 回放。 |
| 缺 Python | 优先使用可用的 Python 3.11+ 环境。没有就用私有 Markdown 表按同样次序记录题号、原题、对话代号、当前操作、时间和缺项，按脚本中相同提示完成可做的步骤。切勿声称脚本已运行。 |

原生功能随账号及界面变化，找不到时不要猜菜单或绕过权限。参见 [ChatGPT 项目](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)、[网页搜索](https://help.openai.com/en/articles/9237897-searching-the-web-with-chatgpt)、[使用条款](https://openai.com/policies/terms-of-use/) 和 [服务协议](https://openai.com/policies/services-agreement/)。
