# JackLoom 2.3 中文使用指南

JackLoom 帮助 Codex 决定什么时候由主控独立完成任务，什么时候需要协作。安装后直接描述需求即可。日常查代码、修改多个文件、运行测试，默认都从 **0 个子智能体** 开始。

[安装选择](#install) · [日常使用](#usage) · [模型与并发](#profiles) · [从旧版升级](#upgrade) · [用量统计](#usage-report) · [备份与卸载](#backup) · [排错](#troubleshooting)

<a id="install"></a>
## 1. 选择安装范围

| 你的需求 | 建议方式 | 生效范围 |
| --- | --- | --- |
| 自己经常切换项目，希望新项目直接可用 | 全局安装 | 本机当前用户，项目可覆盖 |
| 团队希望把规则、角色和模型配置一起纳入 Git | 项目安装 | 指定项目，需将对应文件提交到团队仓库 |
| 已有 2.1 项目副本，准备统一维护 | 先全局安装，再检查重复项 | 保留项目文件，按需在本机停用重复技能 |

通常选一种方式即可。已经全局安装的用户可以直接看[日常使用](#usage)。全局安装不会将设置同步到其他电脑或其他系统用户。

### 准备环境

需要 Git、可用的 Codex 和 Python 3.11 以上版本。Windows 写入全局配置时，Python 3.11 系列至少需要 3.11.10，3.12 系列至少需要 3.12.4，也可以使用 3.13 及以上版本。脚本只使用 Python 标准库。如果系统使用 `python3`，请将下文的 `python` 替换为 `python3`。

```sh
git --version
python --version
git clone https://github.com/wuq7440-commits/jackloom.git
cd jackloom
```

**先确认命令在哪个目录执行。** 下文称含有 `setup.ps1`、`setup.sh` 和 `scripts/` 的目录为“源码目录”，你正在开发的仓库为“目标项目”。如果已经克隆过 JackLoom，直接进入原源码目录。示例中的 `../my-project` 需要替换成实际项目路径，含空格的路径请加引号。

### 方式 A · 全局安装

在源码目录执行。先关闭正在编辑 Codex 配置的程序，查看预演结果后再安装。

```sh
python scripts/jackloom_global.py install --dry-run
python scripts/jackloom_global.py install
python scripts/jackloom_global.py doctor
```

预演只列出计划变更。实际写入前会显示备份目录。安装后新开一个 Codex 会话，在任意项目中试用。也可以指定项目检查。

```sh
python scripts/jackloom_global.py doctor --project "../my-project"
```

确认 `Installed` 与 `source` 版本一致，检查 `Root`、`Child limit` 和五个角色。出现 `Project config` 只表示发现项目配置。出现 `Potential duplicate` 或 `Conflict` 时，参看[重复项处理](#upgrade)和[排错](#troubleshooting)。

| 用户文件 | 安装器做什么 |
| --- | --- |
| `~/.agents/skills/jackloom/SKILL.md` | 安装当前用户的调度技能 |
| `~/.codex/AGENTS.md` | 在标记区块中加入调度规则，保留个人说明 |
| `~/.codex/config.toml` | 补齐缺失的主控、推理强度、并发上限，保留既有模型、插件、MCP、权限配置 |
| `~/.codex/agents/*.toml` | 安装五个具名角色，遇到同名非托管文件会停止 |
| `~/.codex/jackloom/installation.json` | 记录版本、托管区块、角色文件摘要和技能排除项 |
| `~/.codex/jackloom/backups/` | 存放分时间戳的备份和清单 |

`~` 表示当前用户主目录。设置 `CODEX_HOME` 会改变上表中 `~/.codex` 的位置，用户技能仍在 `~/.agents`。同一系统用户建议固定使用一个 Codex 主目录，避免多个安装记录管理同一份技能。

### 方式 B · 项目安装

在源码目录中，按操作系统任选一条命令。

| 环境 | 命令 |
| --- | --- |
| Windows PowerShell | `powershell -ExecutionPolicy Bypass -File .\setup.ps1` |
| PowerShell 7 | `pwsh -File ./setup.ps1` |
| macOS / Linux | `sh setup.sh` |

1. 输入一个已存在的目标项目目录，不能选择 JackLoom 源码目录本身。
2. 选择 Pro 或 Plus。两项都安装 Balanced 模板，实际模型可用性取决于当前 Codex 环境。
3. 分别选择是否安装 `.codex`、`.agents`、`AGENTS.md`。已有业务规范时，跳过覆盖 `AGENTS.md`，再参考[模板](../AGENTS.md)手动合并调度规则。
4. 核对覆盖清单，特别是审批和沙箱配置。对已有文件的覆盖确认默认选“否”。旧版 `astra-orchestrator` 目录默认保留，删除前请先检查是否有自定义内容。
5. 进入目标项目核验。第一条命令需要已安装完整的 `.codex` 组件。

```sh
python .codex/jackloom.py --check balanced
git status --short
git diff -- .codex .agents AGENTS.md
```

新文件在 `git diff` 中可能看不到，请同时核对 `git status`。完成后新开 Codex 会话。

<a id="usage"></a>
## 2. 日常使用

下面的提示写在 **Codex 对话框** 里。普通任务无需输入命令，也无需每次手动选择模式。

| 模式 | 何时使用 | 行为 |
| --- | --- | --- |
| `auto` | 日常默认 | 主控先独立处理，遇到具体阻塞、明确协作需求、适合拆分的工作或高风险审查时才委派 |
| `solo` | 明确要求全程单体 | 不创建子智能体。需要独立审查时会注明待审查 |
| `fast` | 路径已知的小改动 | 主控直接修改并做针对性验证 |
| `analyze` | 先判断怎么做 | 主控给出相关文件、耦合关系、风险和验证建议。只要分析时请明确写“不要修改” |
| `vertical` | 接口、业务规则和测试互相依赖 | 同一负责人处理完整改动，避免多人分别猜测同一规则 |
| `parallel` | 存在独立任务 | 先确定共享接口、文件归属、合并顺序和验收命令，再分工 |

### 2.3 的日常操作

直接说“提交暂存区的改动”或“推送当前分支”即可。主控检查暂存差异或待推送范围和目标，默认独立完成。写提交信息、改文案、启动项目、运行已有测试也无需手动指定单体模式。

只有明确要求独立审查、项目规定必须审查，或实际变更涉及尚未审查的高风险行为时，才启动 Reviewer。文件名、关键词、改动规模和 Git 操作本身都不足以触发审查。

例如，只改权限页面的提示文字由主控处理。若实际修改了权限判断，则需独立审查。项目允许时，主控核对已通过独立审查的版本或差异、行为和相关依赖，复用仍有效的结果。后续有变化时，只复审受影响的高风险部分及其交互。明确指定单体时，未满足的审查仍标为待完成。

**只排查，不改代码**

```text
$jackloom
Mode: analyze
分析订单导出超时的原因，列出调用路径和最小验证步骤。不要修改任何文件。
```

**明确限制为单智能体**

```text
$jackloom
Mode: solo
修复列表清空筛选后页码没有重置的问题，运行相关测试并说明结果。
```

**有条件地并行**

```text
$jackloom
Mode: parallel
接口协议已经确定。分别实现移动端展示和后端导出测试。
先列出各自可修改的目录和验收命令，发现需要改协议时先停下来说明。
```

涉及数据库迁移、破坏性数据修改、权限、支付、生产配置、安全敏感行为或重大架构调整时，工作流要求独立审查。如果显式指定 Solo，主控会说明审查尚未完成。项目要求的 Spec、审批和测试仍然有效。调度规则由 Codex 执行，不能替代仓库的权限控制和 CI 检查。

<a id="profiles"></a>
## 3. 模型、并发和换档

模式决定怎么分工，档位决定协作时的模型和并发上限。**Balanced 的 3 表示最多同时运行 3 个子智能体，日常任务可以是 0 个。** 主控不计入上限。

| 档位 | 主控 | 探索、研究、测试 | 实现 | 独立审查 | 并发上限 |
| --- | --- | --- | --- | --- | --- |
| Eco 节省 | Astra medium | Luna medium | Luna medium | Astra high | 2 |
| Balanced 均衡 | Astra medium | Luna medium | Sol medium | Astra high | 3 |
| Deep 深度 | Astra high | Sol medium | Astra high | Astra xhigh | 4 |

模板模型为 `gpt-6.3-astra`、`gpt-6.2-sol`、`gpt-6-luna`。五个具名角色分别是 `explorer`、`researcher`、`tester`、`worker` 和 `reviewer`。未指定角色的子智能体沿用宿主默认值。

- **单次任务**可以直接写“节省模式，定位这个问题”或“深度模式，审查这次改动”。当前会话主控不会因此换模型，固定角色和运行环境的限制仍然生效。
- **全局安装**使用 Balanced 角色模板，并保留已有的全局主控和并发设置。2.3 的全局管理脚本没有永久换档命令。
- **项目永久换档**需要目标项目里有完整的 `.codex` 组件。以下示例将项目切到 Eco 并核验。脚本会修改项目配置文件，修改后新开会话。

```sh
python .codex/jackloom.py --apply eco
python .codex/jackloom.py --check eco
```

切到 Deep 时把两条命令里的 `eco` 换成 `deep`。恢复默认档位使用 `balanced`。不带参数的 `--check` 按 Balanced 校验。不要在用户的 `~/.codex` 目录运行项目换档工具。

<a id="upgrade"></a>
## 4. 从旧版迁移与日常更新

### 已装过项目版，第一次改用全局版

先在源码目录确认本地改动，再更新代码。首次安装全局版使用 `install`。

```sh
git status --short
git pull --ff-only
python scripts/jackloom_global.py install --dry-run
python scripts/jackloom_global.py install
python scripts/jackloom_global.py doctor --project "../my-project"
```

若发现项目内已有 `.agents/skills/jackloom/SKILL.md`，并希望这台电脑统一加载全局技能，执行以下命令。

```sh
python scripts/jackloom_global.py update --prefer-global "../my-project" --dry-run
python scripts/jackloom_global.py update --prefer-global "../my-project"
python scripts/jackloom_global.py doctor --project "../my-project"
```

看到 `Local skill disabled` 表示用户配置中已经停用该路径的项目技能。这个选项可重复传入多个目录，也可以在首次 `install` 时使用。它保留项目里的角色、模型和业务规则，后续 `update` 会沿用排除项。它只处理名为 `jackloom` 的项目技能，旧的 `astra-orchestrator` 需要另行核对。

如果要撤销其中一个排除项，2.3 暂无单独移除命令。先记下仍需保留的目录，备份后卸载全局版，再用需要保留的 `--prefer-global` 参数重新安装。不要直接改安装记录。

### 已装全局版，更新到新版本

```sh
git status --short
git pull --ff-only
python scripts/jackloom_global.py update --dry-run
python scripts/jackloom_global.py update
python scripts/jackloom_global.py doctor
```

更新只读取当前源码目录。单独执行 `git pull` 不会更新已安装的副本。若显示 `Changes: none`，本次无需写入。使用项目版的团队要重新运行项目安装器，并在目标项目核对差异。升级会重新安装 Balanced 模板，之前使用其他档位时需重新换档。

<a id="usage-report"></a>
## 5. 查看 Token 与额度变化

在源码目录运行。第一条列出最近的会话。将 `ROOT_ID` 换成列表中的主会话 ID 或唯一前缀。

```sh
python scripts/token_usage.py --list --limit 10
python scripts/token_usage.py --root ROOT_ID
python scripts/token_usage.py --root ROOT_ID --turn latest
python scripts/token_usage.py --root ROOT_ID --format json
```

| 想看什么 | 参数 |
| --- | --- |
| 最近一次使用了子智能体的会话 | `--latest`，会跳过纯单体会话 |
| 指定会话的某一轮 | `--root ROOT_ID --turn TURN_ID`，轮次 ID 可使用唯一前缀 |
| 限定日志日期 | `--date YYYY-MM-DD`，跨日会话建议去掉日期限制 |
| 自定义日志位置 | `--sessions-dir "实际日志目录"`，默认读取 `~/.codex/sessions` |
| 包含自动审批线程 | `--include-guardian` |

比较时分别看未缓存输入、缓存输入、输出、耗时和参与角色。单轮报告按时间窗口归集子线程记录，旧日志缺少逐次用量时可能显示为 0。账户额度变化还会受其他会话和窗口重置影响，不能直接用来计算某个任务的准确费用。详见[统计口径](token-usage.md)。

<a id="backup"></a>
## 6. 备份、卸载与恢复

以下命令在源码目录执行。全局安装、更新或卸载发生实际写入时，都会先备份。也可以随时手动备份。

```sh
python scripts/jackloom_global.py backup
python scripts/jackloom_global.py uninstall --dry-run
```

确认预演清单后再执行卸载。

```sh
python scripts/jackloom_global.py uninstall
```

卸载会移除受管文件、指令区块、配置区块和工具添加的技能排除项。已有项目副本可能重新生效。项目安装没有对应的一键卸载命令，需根据项目版本记录或安装前备份逐项恢复，保留其他工具共用的配置。

**恢复时先确定要回到哪个时间点。** 备份目录中的 `manifest.json` 记录原始路径和 SHA-256 摘要，非空摘要对应同名的 `.bak` 文件。摘要为 `null` 表示当时没有该文件。

1. 关闭正在编辑配置的程序，保留当前文件副本。
2. 找到变更前的备份，用 `manifest.json` 核对保存路径和文件摘要。
3. 对比当前文件与备份。对于后来新增了个人设置的 `config.toml` 或 `AGENTS.md`，只合并需要恢复的部分。恢复整套安装时要保证安装记录和受管文件来自同一次备份。
4. 新开会话检查。恢复到已安装状态后运行 `doctor`，恢复到未安装状态时显示 `Installed: no` 属于预期。

备份在卸载后仍会保留，可能包含个人配置和凭据。请存放在私有目录，避免提交到 Git 或贴到公开问题中。

<a id="troubleshooting"></a>
## 7. 常见问题

| 现象 | 建议处理 |
| --- | --- |
| 新项目找不到技能 | 新开会话，确认安装和使用 Codex 的系统用户相同，再核对 `CODEX_HOME` 与用户技能路径 |
| `AGENTS.override.md shadows personal instructions` | 检查用户目录下的覆盖文件。先确认哪些规则应生效，再手动合并需要保留的内容 |
| `unmanaged file exists` 或角色冲突 | 已有同名文件或角色。先备份并比较用途，保留自定义实现时不要直接覆盖 |
| `managed file modified or missing` 或 `managed block modified or missing` | 保存个人修改，对照最近一次正常安装的版本恢复受管部分，再预演更新或卸载 |
| `removing managed blocks would change user TOML semantics` | 检查受管表头下后来添加的键。备份后把这些设置放到独立、归属明确且合法的表中，再预演 |
| `linked path refused` | 检查符号链接、目录联接或重定向。不要用强制覆盖绕过路径检查 |
| `concurrent edit` 或文件被占用 | 结束其他安装任务和配置编辑，重新检查差异，再运行预演 |
| `Absent from model cache` | 对照当前账户可用模型核验。缓存可能过期，存在缓存记录也不保证有调用权限 |
| 旧版 CLI 在特定项目中启动失败 | 先检查项目自己的 `.codex/config.toml`。2.3 模板用 `agents.max_threads`，可对比更新旧模板，并保留项目权限配置 |
| 想知道是否真的省额度 | 选同一类任务对比单体和协作记录，考虑缓存、重试、耗时和返工，避免用一次结果推算长期收益 |

`doctor` 会检查当前用户配置中已知的项目根目录和显式传入的目录，不会扫描整块硬盘。退出码 0 表示本次检查通过，1 表示需要安装、更新或处理发现的问题，2 通常表示参数或执行错误。

更多说明见[路由规则](jackloom-routing.md)、[用量统计](token-usage.md)和[源码验证命令](../README.md#verify-the-source-checkout)。
