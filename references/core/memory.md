# 精简本地档案

## 首次征求明确同意

在当前咨询已经能提供帮助后再介绍可选记忆。先说明保存哪些内容、保存路径、用途和管理方式，等待明确答复。例如可以这样问。

> 要不要在你指定的本机私人目录保存一份精简档案？内容包括关系别名、当前问题、你确认的关键事实、行动和实际进展，用于下次续聊。默认不保存完整聊天和图片。你随时可以查看、修改、暂停或删除。它是本地明文文件，设备使用者可能看到，也可能被你的同步或备份软件复制。你可以继续只在本次对话聊。

沉默、继续咨询、同意一次建议都不等于同意保存。用户同意后再确定专用目录，例如用户数据目录中的 emotion-master-private。保存范围改变或新参与者进入时重新确认适用授权。不要放在仓库、Skill目录或其子目录。通过脚本保存之前，确保精简输入文件也放在已同意的私人目录中，避免先在Git目录生成个人资料。

## 工具契约

连续跟进的案例可以在原案例上增加 journal。用当地日期运行 `recall --case-id relation-01 --brief --as-of 2026-12-28`，省略日期默认运行机器的本地日期。新增、纠正之前仍用 --summary-only 读取完整当前记录，再按原版号保存。旧记录缺少 journal 时保留原有行为。有 journal 时简报用 review 代替容易过时的 summary 和 next_check，完整记录仍可查。第一次转换前把需要沿用的约定、行动与本人原话逐一核实，不能丢掉旧限制。

### 只看同一个困扰

用户同意查看这个议题，并且已知一条仍有效、带主题的匿名记录编号时，可以用 `recall --case-id relation-01 --focus-note e2 --as-of 2027-01-08`。编号可以从之前授权的手记或简报取得，命令行不传私人原话。不能定位时请用户选案例，禁止跨档案猜测。

- 仅比较同一案例中去掉两端空白后主题相同的记录。最多展示最近两件支持事例和一件不同的经历，另给各自总数。相同经历只算一次，有反例优先保留，再优先保留带结果的行动。记录日期不能代替事件发生时间。
- 猜想、原话、计划各保留同主题最近一条，单独看待。锚定记录若不在选取范围，单独返回供用户核对。当前案例的限制、日记中的边界和撤回另行保留，不能据此推断对方愿意重新联系。
- `insufficient` 表示独立支持事例不足两次，`candidate` 也只是一条待核对的线索。过期、被更正、被撤回、尚未记录或没有主题的编号不能用来打开一段历史。选不到就报告缺口，不自动扩大读取范围。
- 此视图只用于比较。未标日期的案例限制是当前提醒，回看过去时需要另行核实。存储仍是完整快照，减少的是送给宿主的材料。确认长期结论和修改档案仍需检查当前完整记录。

### 每轮怎样记

只追加本轮新信息。先检查用户是否允许本轮读写和设备是否安全。按用户原话决定诉求、情境、风险与联系条件，必要时用路由器核对。新内容先在会话中预览，核对后才写入。不要把聊天原文整段复制进去。以下是 journal 的一个片段。

当用户提到能被别人看到的设备，先停下读写。不要在那台设备上展示旧记录。换设备后，过往的施压经历仍值得留意，但当前能否私下使用、本人是否愿意恢复记录要分开确认。确认后只补本人同意留下的变化，例如“本月改由其他人排班”。中间没记录的事保持未知。收到“这次单独聊”时，先跳过召回，再处理这条来信。

```json
[
  {"id":"e1","recorded":"2026-12-28","kind":"plan","text":"下周三停课"},
  {"id":"e2","recorded":"2027-01-08","kind":"action","episode":"dinner1","topic":"临时改期","text":"饭前先问对方几点到","outcome":"等不到确认就先吃，晚上没有再争"},
  {"id":"e3","recorded":"2027-01-08","kind":"reflection","text":"希望时间说得准","quote":"我想要的是有个准信"}
]
```

- id 为本案例内唯一匿名编号，recorded 是用户报告日。text 写一个有来源的事实或感受。kind 取 event（实际发生）、plan（约定或打算）、action（确实做过）、boundary（当前限制）、guess（待核实）、reflection（本人认可）、withdrawn（撤回）。不保存无用猜测。reflection 必须有用户本人说过的 quote。action 的 outcome 只填已观察到的结果。
- 有明确截止日可写 until，格式 YYYY-MM-DD，当天仍有效。按记录日解析单一的明天、后天、下周几和下个月等常见说法。下个月仅用月底作过期检查。多义、重复性安排或时间范围先向用户核实。既有边界不会因时间自动解除。
- 同一经历复述沿用 episode，独立经历各有编号。topic 复用同一具体行为的短语，不能只写关系类型。相反经历用同一 topic 和 exception=true。只有 event 和 action 可贡献重复证据。编号和主题由宿主结合原话核对。更正用 replaces 指向被替换的旧 id 并补齐新内容。撤回用 withdrawn 和 replaces；未撤销的其他限制继续有效。
- 一案最多80条，单条各文字字段最多360字符，保存输入仍限40000字节。容量紧张时先让用户决定哪些合并或导出，保留反例、未解除限制和纠正链。简报的字段解释见[长期复盘](longitudinal-learning.md)。

使用Python 3.9+标准库CLI [memory.py](../../scripts/memory.py)。所有命令都需要 `--root PRIVATE_DIR`。下面的 PRIVATE_DIR、INPUT_JSON、DEST_JSON 是占位路径，调用时替换成真实绝对路径，按当前shell正确引用。

```text
python scripts/memory.py --root PRIVATE_DIR status
python scripts/memory.py --root PRIVATE_DIR grant --confirm-consent
python scripts/memory.py --root PRIVATE_DIR list-cases
python scripts/memory.py --root PRIVATE_DIR recall --case-id relation-01 --brief
python scripts/memory.py --root PRIVATE_DIR recall --case-id relation-01 --focus-note e2 --as-of 2027-01-08
python scripts/memory.py --root PRIVATE_DIR recall --case-id relation-01 --notebook --as-of 2026-12-28
python scripts/memory.py --root PRIVATE_DIR recall --case-id relation-01 --summary-only
python scripts/memory.py --root PRIVATE_DIR save --case-id relation-01 --input INPUT_JSON --expected-revision 0
python scripts/memory.py --root PRIVATE_DIR show
python scripts/memory.py --root PRIVATE_DIR pause
python scripts/memory.py --root PRIVATE_DIR resume --confirm-consent
python scripts/memory.py --root PRIVATE_DIR export --destination DEST_JSON
python scripts/memory.py --root PRIVATE_DIR delete-case --case-id relation-01 --confirm
python scripts/memory.py --root PRIVATE_DIR revoke --confirm
python scripts/memory.py --root PRIVATE_DIR purge --confirm
```

`--confirm-consent` 表示外部已经取得用户确认，脚本本身无法验证确认来源。由用户直接调用，或由支持可信用户确认的宿主调用。纯对话宿主提供便携手记。删除命令中的 `--confirm` 同样要求对应的用户指令。

- grant开启记忆。pause保留已有资料，禁止咨询召回和保存。用户仍可主动查看、导出、删除。
- 用户想带走个人复盘时用 --notebook。它从 journal 整理本人说过的话、做过的事与反馈、重复事件与例外、未解除的限制。所有日期均为记录日。仅返回文本，不另写文件。先给本人检查，分享前自行删去不想透露的内容。旧记录只有摘要时，用已获准的完整当前记录与用户一起整理。
- resume需要重新确认恢复授权。revoke撤销记忆并删除脚本管理的全部案例，保留撤销状态。purge删除状态文件，可处理损坏状态。删除后只留下不含个人信息的锁文件。
- `list-cases` 只列案例 ID、关系简述和目的。确认案例后先用 `recall --brief` 取目标、摘要、限制、未知、行动与反馈、下次核对项及约定范围和状态。返回的 `partial=true` 表示资料不全。涉及联系人、边界、模式判断、证据核对或更新前，用 `recall --summary-only` 取完整当前记录和版本。禁止把简报当成完整记录覆盖保存。完整历史和 `show` 用于用户主动查阅。
- 同一次经历的不同叙述共用 `context.events[].episode_id`，不同经历才分配不同匿名编号。个人感受用 `insights[].kind=observation`，兼容旧记录缺省值。归纳反复模式必须标 `kind=pattern`，引用至少两次不同经历的当事人陈述或用户报告。编号由宿主核实，脚本无法判断两段文字是否来自同一件事。旧观察不可直接当作已验证的模式。
- save写入完整当前摘要，必须先召回当前revision，新案例用0。相同内容重试不重复记事件。并发过期更新拒绝写入，读取新版再合并事实。
- 每个案例保留最近50次更新，最多30个案例。需要保留更早进展时先由用户选择导出。达到案例上限先由用户选择删除对象。
- 同一行动状态回退或从已完成改为已拒绝须有真实纠错依据，再用 `--correction`。新尝试用新行动编号。更新事件保留旧摘要用于回查，敏感信息需要删除时删除整个案例并按用户要求重新建最小摘要，明确旧事件也会被删除。
- 正常保存使用文件锁和原子替换，损坏档案报错并停止，禁止自动重置。revoke和purge清理专用目录内的 `.emotion-master-writing-*.tmp`。导出先在目标目录写完才发布，不覆盖已有文件。非Windows目标文件系统必须支持硬链接。进程异常中断时，外部导出目录也可能留下临时文件。输入JSON、外部临时文件与导出副本由用户管理。
- 这些命令管理本机文件，无法删除聊天平台历史、云同步或用户自行备份的副本。需要时明确列出仍由其他系统管理的副本。

## 精简案例结构

这里只用合成数据示范。字符串最多1200字符，未知项可空。保存前由用户纠正关键事实，别名和来源位置不含真实身份。required字段为relationship、goal、summary、source。

```json
{
  "relationship": "已婚，同住，单人咨询",
  "goal": "商量晚间照护分工",
  "summary": "用户报告这周三次独自哄睡，伴侣尚未参与本次咨询",
  "needs": "稳定休息和共同承担",
  "partner_position": "待本人确认",
  "constraints": "用户报告两人工作时间不同",
  "recommendation": "提出一项明确的完整照护责任",
  "tradeoffs": "需要协调工作与休息",
  "unknowns": "对方可承担的时段",
  "next_check": "谈过以后看双方明确回应",
  "source": "用户本轮陈述",
  "action": {
    "id": "care-01",
    "text": "提出周三晚间照护安排",
    "status": "selected",
    "source": "用户说准备去谈"
  }
}
```

action可省略。agreed必须增加partner_source，说明双方确认的出处。attempted与completed必须有feedback，记录真实执行与结果，source指向实际反馈。结构校验只能检查这些字段存在，代理仍须核对证据是否真的支持它们。没有真实结果时保留selected或agreed。复杂案例多项行动可分别放在不同议题案例中，保持每份摘要只跟踪当前关键行动。

## 可选的多方关系与手记

旧档案保持可读。需要保存结构化信息时，在案例内添加 `context`，只填写必要数组。以下为合成示例。

```json
{
  "participants": [
    {"id": "me", "alias": "我", "kind": "person"},
    {"id": "a", "alias": "A", "kind": "person"}
  ],
  "events": [
    {"id": "e1", "author": "me", "kind": "direct_statement", "text": "我愿意周三见面", "source": "本人陈述"},
    {"id": "e2", "author": "a", "kind": "direct_statement", "text": "周三可以", "source": "已核对说话人的消息"}
  ],
  "agreements": [
    {"id": "g1", "participants": ["me", "a"], "scope": "周三见面", "status": "confirmed", "evidence": ["e1", "e2"]}
  ],
  "insights": [
    {"id": "i1", "text": "我更在意时间说清楚", "scope": "约见", "status": "confirmed", "evidence": ["e1"], "exceptions": [], "confirmation": "用户确认这句话"}
  ]
}
```

- `kind` 可为 `person`、`ai`、`fictional`、`unverified`。事件可为当事人直接陈述 `direct_statement`、本人转述 `user_report`、平台内容 `platform_content` 或生成文本 `generated`。脚本检查记录和引用的结构，来源真实性需按材料规则核对。
- 约定区分 `proposed`、`reported`、`confirmed` 和 `withdrawn`。`confirmed` 需要每位参与者的直接陈述。用户转述和生成文本可以成为体验材料，无法作为每位参与者的直接确认。真实撤回按当事人陈述处理。
- 发现区分 `candidate` 与 `confirmed`。必须引用当前案例的事实，按需记录例外，确认时附用户认可的依据。删掉或改变来源时更新相关发现，无法核实时先移出当前手记。
- 当前实现仍用 JSON 快照保留修订历史。若用户要清除旧历史中的敏感内容，按其授权删除案例，必要时以新的精简内容重建。

## 宿主差异

路径访问失败时说清当前未保存，继续提供本轮咨询。跨会话只有在实际加载到已获授权的目录后才能召回。文件使用本机账户权限，未实现加密或双人分权验证，敏感或受监控设备场景优先使用无档案模式。用户明确要求删除后只报告实际完成的范围。
