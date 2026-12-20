# 中文工科论文润色与复核 · 2.0

**academic-humanizer-zh** 帮助作者把论文写得更自然，同时看住数字对应的部件、工况和证据。适合中文工科毕业论文、机械设计说明书、文献综述和工程报告。支持只提意见、按本人范文润色、双稿复核和按依据纠错。

[快速安装](#快速安装) · [各平台目录](#各平台目录) · [使用示例](#使用示例) · [本地检查](#本地检查) · [验证与限制](#验证与限制)

> **2.0 新增**　[26 类中文写作现象与保留条件](references/patterns.md)、[本人文风和段落示例](references/voice.md)、同一数值的上下文对照、12 个平台的离线安装方式和单文件导出。保留原有的 [17 条编辑规则与 18 项自检](references/edit.md) 和 [工程与 Word 核查](references/engineering.md)。

## 快速安装

从 [v2.0.0](https://github.com/gudu7560-del/academic-humanizer-zh/tree/v2.0.0) 下载并解压，进入包含 `SKILL.md` 的目录。私有仓库需要已获访问权限的账号。选择一种方式即可。

### 本地安装

有 Python 3.9 或更新版本时，按所用客户端选择一条命令。仅复制技能所需的文件，不联网，不安装依赖。部分系统需用 `python3` 代替 `python`。

```sh
python scripts/install.py --agent claude-code --user
python scripts/install.py --agent codex --user
```

只给某个项目安装时，将 `--user` 换成 `--project "项目根目录的实际路径"`。添加 `--dry-run` 可预览。已有同名技能且内容不同时，安装会停止。升级前把旧目录移到技能搜索路径之外备份，避免同名版本并存。

### 手动安装或使用 Skills CLI

无需 Python 即可使用文字规则。把解压后的文件夹命名为 `academic-humanizer-zh`，放入下表的任一适用目录。例如 `~/.claude/skills/academic-humanizer-zh/SKILL.md`。不要只复制入口文件，保留 `references`、`agents`、`scripts` 和 `NOTICE.md`。

已使用 Vercel Skills CLI 的用户也可从目标项目安装本地副本。将下面的路径换成已解压的技能根目录，按需保留一个客户端名。这个途径需要 Node.js 和可用的 Skills CLI。

```sh
npx skills add "/path/to/academic-humanizer-zh" --agent claude-code codex --copy
```

## 各平台目录

下表中的平台名链接到相应的说明。`~` 指用户主目录。所有目录都应再包含一层 `academic-humanizer-zh`。同一目录可被多个客户端发现，无需重复安装。云端会话可能需要将技能放在远程项目内。

| 平台 | `--agent` | 项目目录 | 用户目录 |
| --- | --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude-code` | `.claude/skills/` | `~/.claude/skills/` |
| [Codex](https://developers.openai.com/codex/skills) | `codex` | `.agents/skills/` | `~/.agents/skills/` |
| [Cursor](https://cursor.com/docs/skills) | `cursor` | `.cursor/skills/` | `~/.cursor/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `gemini-cli` | `.gemini/skills/` | `~/.gemini/skills/` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `github-copilot` | `.github/skills/` | `~/.copilot/skills/` |
| [OpenCode](https://opencode.ai/docs/skills/) | `opencode` | `.opencode/skills/` | `~/.config/opencode/skills/` |
| [Kiro](https://kiro.dev/docs/skills/) | `kiro` | `.kiro/skills/` | `~/.kiro/skills/` |
| [Cline](https://docs.cline.bot/customization/skills) | `cline` | `.cline/skills/` | `~/.cline/skills/` |
| [Qoder](https://docs.qoder.com/extensions/skills) | `qoder` | `.qoder/skills/` | `~/.qoder/skills/` |
| [Google Antigravity](https://antigravity.google/docs/skills/) | `antigravity` | `.agents/skills/` | `~/.agents/skills/` |
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | `openclaw` | `skills/` | `~/.openclaw/skills/` |
| [Devin Local](https://docs.devin.ai/desktop/devin-local/customizations) | `devin` | `.devin/skills/` | `~/.config/devin/skills/` |

旧版 Windsurf 可按其客户端支持情况将目录放入项目的 `.windsurf/skills/`。OpenClaw 使用默认配置时按表安装，项目路径应指向实际工作区。

### 单文件使用

无法加载技能目录的聊天客户端可以粘贴或附加导出的 Markdown，并说明要处理的范围。此方式包括完整编辑规则和来源说明，不运行 Python，也不自动检查 Word 对象。若使用 Google Cloud Code，可在配套对话工具支持文本输入时采用这种方式。

```sh
python scripts/install.py --portable "academic-humanizer-zh.md"
```

## 使用示例

安装后新开对话。在 Claude Code 中输入 `/academic-humanizer-zh`，在 Codex 中输入 `$academic-humanizer-zh`，其他客户端可按名称请求调用技能。

> 用 academic-humanizer-zh 只诊断第 3 章，逐段指出重复句式、文献归属不清和缺乏依据的结论，先不要改文件。

> 按我提供的两段范文润色第 4 章，保留公式、引文、参数和工况。只借鉴写法，别把范文的试验结果带进来。

> 对比原稿和修订稿。重点检查前后轴载荷、峰值和平均值、仿真和实测有没有混淆，列出需要核对的段落。

**改写示例**　以下使用演示数据，假设作者允许按证据收窄结论。

- 原句　通过对试验结果的分析可以看出，在载荷为 500 N 的工况下，测得的最大位移为 0.32 mm，充分证明了该结构安全可靠。
- 修订　在 500 N 载荷下，实测最大位移为 0.32 mm。
- 复核　原稿未提供允许位移或其他判据。若只授权润色，保留作者的判断并单列证据缺口。

## 本地检查

从技能根目录运行，使用 Python 3.9+ 标准库。输入可以是 UTF-8 TXT、Markdown 或 DOCX。脚本只读文件，向标准输出写入 JSON。请将论文保存在仓库外。

```sh
python scripts/audit.py "../原稿.docx"
python scripts/audit.py "../原稿.docx" "../修订稿.docx"
```

单稿显示措辞和句式提示。双稿另列技术标记的增加、减少、顺序变化和 **需复核** 的段号。DOCX 对比还会检查正文表格、绘图、域、公式和书签 XML，格式调整也可能触发提示。

| 原稿 | 修订稿 | 2.0 提示 |
| --- | --- | --- |
| 前轴 500 N，后轴 300 N | 后轴 500 N，前轴 300 N | 两个数值对应的对象都改变了 |
| 均载假设下，静力计算所得最大应力为 80 MPa | 试验测得最大应力为 80 MPa | 均载条件消失，计算变成实测 |
| 见图 3-2[5] | 见图 3-3[6] | 图号和引文编号改变 |

## 验证与限制

在源码根目录运行 `python -m unittest discover -s tests -v`。用[试用案例](tests/edits.md)检查模型在不同指令下是否保留原意。2.0 发布前在 Windows 上用 Claude Code 和 Codex CLI 验证了技能发现，另用 Vercel Skills CLI 检查本地安装。12 种平台均做了临时目录安装测试，尚未逐一验证其客户端对话效果。

上下文检查依赖词表和局部匹配。同值重复、跨句指代、换算和复杂表格可能误报或漏报。26 类写作判断由 Agent 结合语境执行，脚本只覆盖其中一部分。工具不验证计算推导、引用真伪、图片内容或分页，也不计算 AI 生成概率或保证检测降幅。默认不向第三方检测服务提交论文，使用云端模型时请另行确认平台的数据处理方式。

[技能入口](SKILL.md) · [方法来源与上游 MIT 许可](NOTICE.md)
