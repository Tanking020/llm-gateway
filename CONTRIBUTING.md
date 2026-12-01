# 贡献指南（Contributing）

> 本文件是**改这个仓库必须满足的条件**。它由项目的工程规范提炼而来：
> 只保留「不做会出问题」的硬约束，详细解释与事故复盘在
> [docs/dev-environment.md](docs/dev-environment.md)。
>
> 本仓库不含过程笔记（能力路线、自检题、机制长文）—— 它们与具体项目解耦，
> 不参与这个仓库的交付，也不列入「改了什么要更新什么」的清单。

---

## 1. 环境准备

```bash
uv sync                 # 按 uv.lock 还原依赖（含 Python 3.12）
cp .env.example .env    # Windows: Copy-Item .env.example .env
```

- **不要**用系统 Python / 全局 pip：所有命令加 `uv run` 前缀。
- `.env` 里放真实密钥；`.env.example` 里只放键名与示例值。**`.env` 永不提交**。
- 启动服务用 `uv run python -m app`（`settings.host/port/debug` 才会生效）。

## 2. 质量门（提交前必须全绿，CI 会再跑一遍）

```bash
uv run python scripts/check.py           # 五道门全跑（前一道红就停）
uv run python scripts/check.py --list    # 看每道门实际跑的命令
uv run python scripts/check.py test      # 只跑一道：format / lint / mypy / pyright / test
```

⚠️ **命令与参数只在 [scripts/check.py](scripts/check.py) 定义**（决策 63）—— 同一串命令曾分散在
本文件 / README / RUNBOOK / PR 模板 / CI 五处，失效方式不是「有人写错」，而是**只改了一部分**。

| 门 | 标准 |
|---|---|
| `format` | 0 diff |
| `lint` | 0 error（`--fix` 后仍报的必须手改） |
| `mypy` | `--strict` 0 error；**不允许静默加** `# type: ignore`（要加必须写原因） |
| `pyright` | 0 error。**规则是「并集」**：`mypy` 与 `pyright` 都过才算过。若 pyright 报的写法 mypy 允许 → **改代码**，不加 `# pyright: ignore` |
| `test` | 全绿；**新增行为必须带用例** |

⚠️ **为什么两道类型检查都要跑**（[决策 55](docs/decisions.md)）：两者对**同一个写法**的推断会分叉。
📎 实测 `getattr(obj, "名字", None)`：`mypy` 把它当 `Any` 从此什么错都放行，`pyright` 当 `object` 于是 `int(object)` 报错。
**只跑 `mypy` 会出现「质量门全绿、编辑器一片红」** —— 那不是配置问题，是它真的看不见那个错。

**三条容易踩的规则**：

1. **范围一律用 `.`**，不要缩成 `src/` —— 否则 `scripts/` 与 `tests/` 成了质量盲区。
2. **`.md` 必须排除在 ruff 之外**（`pyproject.toml` 的 `extend-exclude = ["*.md"]`）。
   否则 `ruff format .` 会改写文档里的 Python 示例：刻意对齐的注释被压掉、故意报错的例子被"修好"。
3. **报「全绿」之前先确认命令范围**。带路径的 `mypy src` 与不带参数的结果可能不同。

## 3. 提交规范

| 项 | 规则 |
|---|---|
| 标题 | Conventional Commits：`feat: …` / `fix: …` / `test: …` / `docs: …` / `ci: …` / `refactor: …` |
| 正文 | 中文，写**为什么改**，不写「改了什么」（diff 已经说了） |
| 中文多行 | **必须** `git commit -F <文件>`。PowerShell 下 `-m` 遇到多行 / 引号 / 中文会被解析碎裂 |
| 提交信息文件 | 写 `$env:TEMP\msg.txt`，**绝不放进仓库**（会被 `git add -A` 一起提交） |
| 粒度 | 一个工作单元一提交；能独立跑通的最小单元 |
| 提交前 | `git status` + `git diff --staged` 各看一次 |
| 提交后 | `git --no-pager show --stat HEAD` 核对：**信息说的改动必须真的在里面** |
| 分支 | `feat/xxx` / `fix/xxx` / `chore/xxx` / `docs/xxx` |

> 当前是**单人开发**，日常**直接推 `main`**。强制点在本地 —— 由[决策 64](docs/decisions.md) 定为 **pre-push hook**：
> `git push` 前自动跑五道门，有红就拒绝推送。
>
> **装 hook（每台新机器一次）**：`git config core.hooksPath scripts/git-hooks`
> 临时绕过：`SKIP_GATES=1 git push`（只在明确知道在干什么时用，比如只改注释）。
>
> 大改动（跨模块 / 改接口 / 想留评审记录）仍可开 PR：`feat/xxx` 分支 → PR → 正文按 [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md) 填。

## 4. 代码约定

### 4.1 分层方向（禁止反向 import）

```text
api/  →  services/  →  db/ , core/
schemas.py  ←被 api/ 使用（只放契约，不写逻辑）
config.py   ←任何层可读（只读，不写状态）
```

**上游调用只能出现在适配器**（`llm_client.py`）：路由里**不许** `import httpx`、不许写 `try/except` 翻译上游错误。
这条由 lint 规则 `TID251` 机械保证 —— 违反了 CI 会红。

### 4.2 命名

| 对象 | 规范 | 示例 |
|---|---|---|
| 模块 / 包 | `snake_case` | `chat_service.py` |
| 类 | `PascalCase` | `ChatRequest` |
| 函数 / 变量 / 常量 | `snake_case` / `UPPER_SNAKE_CASE` | `stream_chat()` / `MAX_TOKENS` |
| 内部实现 | 单下划线前缀 | `_build_prompt()` |
| 对外契约 | `XxxRequest` / `XxxResponse` | `ChatRequest` |
| 测试文件 / 函数 | `test_<模块>.py` / `test_<行为>_<条件>_<预期>` | `test_stream_chat_when_client_disconnects_stops_generation` |
| 路由路径 | 名词复数 + 版本前缀 | `/v1/conversations` |

**标识符必须英文**（`src/` / `tests/` / `scripts/` 一律）—— 中文只出现在**注释、docstring、字符串字面量**里。
理由：生态惯例、公开仓库的可读性，以及**中文标识符在编码被破坏时会直接语法错**（注释坏了还能跑）。

### 4.3 注释

- **注释写「为什么必须这样」与「不这样会怎样」，不写「这行在做什么」。**
  代码能表达的不写；边界条件、反直觉的坑、被否决的替代写法要写。
- 单个逻辑单元的连续注释 **≤ 4 行**；docstring 的"为什么"段 **≤ 3 行**。
- **代码里不用 emoji**，需要提醒写 `【注意】：`。

### 4.4 文档里的标记

| 标记 | 含义 |
|---|---|
| ⭐ | 高频 / 容易错 |
| 🟡 | 曾经答错或理解偏过 |
| 📎 | 有配套实测数据 |

**emoji 只用于 `.md`**；`.py` 里一律用 `【注意】：`。

## 4.5 数据库变更流程（改了模型就必须生成迁移）

改动 `src/app/models.py` 后，**必须**生成迁移文件并提交，否则「模型」与「库」会悄悄分叉：

```bash
# 1. 对【空库】生成迁移：autogenerate 算的是「metadata vs 现有库」的差集，
#    若对着已有表的开发库跑，差集会为空 —— 生成的迁移是空的且不会报错
$env:DATABASE_URL = "sqlite+aiosqlite:///$env:TEMP\autogen.db"   # PowerShell
uv run alembic revision --autogenerate -m "add owner_id to conversations"

# 2. 人工 review 生成的文件：列类型、外键 ondelete、索引、downgrade 顺序
# 3. 验证
uv run alembic upgrade head
uv run alembic check          # 期望 No new upgrade operations detected
uv run alembic downgrade base && uv run alembic upgrade head
```

| 规则 | 理由 |
|---|---|
| 迁移文件**必须提交** | 它是部署产物的一部分；CI 与生产都靠它建表 |
| **不要手改** autogenerate 的产物到「看不出来源」 | 要改就在文件顶部写一句为什么，review 时才看得懂 |
| `alembic/versions` **排除在 ruff 之外** | 它是生成物；被改写后下次 regenerate 会产出格式上的假 diff，掩盖真正的 schema 变更 |
| `alembic.ini` **只写英文** | `fileConfig` 用 locale 编码读它，中文在 GBK 环境下会 `UnicodeDecodeError`（坑 K89） |
| 上面第 3 步**已自动化** | `tests/test_migrations.py` 每次 `pytest` 都会跑 `upgrade head` + `alembic check` + DDL 对比 → 忘生成迁移 / 迁移写漏，CI 直接红。手工那三条命令现在只用于**定位**（[决策 33](docs/decisions.md)） |

## 5. 测试约定

| 判据 | 做法 |
|---|---|
| **不碰真上游** | `dependency_overrides` 注入 `tests/fakes.py`；假对象**继承真类**，签名漂移会被 mypy 抓到 |
| **不碰开发库** | `conftest.py` 在 `import app` **之前**设 `DATABASE_URL` 指向 `%TEMP%`；每个测试清表 |
| **走 HTTP，不 import 路由函数** | 测试只认 URL 字符串；中间件 / 异常处理器 / 依赖注入全都真实经过 |
| **断言要有牙** | 每批用例抽 3 ~ 5 处做**变异测试**：故意改坏一行源码 → 看它红不红 → 还原 |
| **常量值要单独钉** | `StrEnum` 防成员名、不防值 —— 拼错的值必须有一条断言钉住 |

更细的说明（10 个文件各测哪层、两个连接池谁占谁、怎么读 pytest 输出）见 [tests/README.md](tests/README.md)。

## 6. 文档约定：改了什么，就要更新什么

> 判据：**换个项目，这条还对吗？** 对 → 不写进本仓库（属跨项目笔记）；不对 → `docs/`。

### 6.1 同步矩阵

> **两层的区别**：`docs/` 是**交付物**（随仓库发布、会被当语料检索、**有守卫**）；
> `llm-gateway-notes/` 是**过程笔记**（工作区外、不发布、**无守卫**，决策 61）。
> ⚠️ 因此：**事实以 `docs/` 为准**，notes 里只写「为什么 / 怎么讲」，**不复制 `docs/` 的表格与数字**。
> 两边冲突时按 `docs/` 改 notes，而不是反过来。

| 触发（你做了什么） | 项目内必须更新（**`docs/` 为重点**） | 外部 notes（建议，无守卫） | 守卫 |
|---|---|---|---|
| 完成一个工作单元 | [docs/DEVLOG.md](docs/DEVLOG.md) §一 追加一行（单元号 / 日期 / 做了什么 / 证据 / 关联编号）；**单元号递增不复用** | — | ⚠️ 无（编号连续性**未**钉） |
| 关闭一条待办 | [docs/todos.md](docs/todos.md) 对应行改 `✅ 已解决（单元号，日期）` + 证据 | — | ✅ `test_doc_sync`（条数 + 编号连续 + 引用存在） |
| 新增 / 拆分待办 | [docs/todos.md](docs/todos.md) 尾部追加编号，**编号永不重用**；头部「共 N 条」同步 | — | ✅ `test_doc_sync` |
| 做一个取舍 / 改设计 | [docs/decisions.md](docs/decisions.md) **三处同时改**：正文加一条（五段）+ 顶部索引表加一行 + 头部「共 N 条」 | 对应专题（为什么 / 怎么讲） | ✅ `test_doc_sync`（计数 + 索引↔正文一一对应） |
| 踩了一个可复现的坑 | [docs/DEVLOG.md](docs/DEVLOG.md) §三 加 `K<n>`（**写出复现方式**）+ §三 标题的 `K1..KN` 范围 | 原理笔记（机制层面） | ✅ `test_doc_sync`（K 范围 + 引用存在） |
| 改了**接口形状** | [docs/architecture.md](docs/architecture.md) + [docs/api.md](docs/api.md) | — | ✅ `test_docs_contract` |
| ↳ 「接口形状」包括：端点增删、**新增必填请求头 / 字段**、**新增错误码或状态码**、响应字段增删 | 同上（📎 2026-11-17 教训：`architecture.md` 改了、`api.md` 漏了 → 文档里 curl 示例全部会 401） | — | 同上 |
| 改了**数据结构** | [docs/architecture.md](docs/architecture.md) ER + 新迁移文件 | — | ✅ `test_migrations` |
| 改了**部署形态**（compose / nginx / 端口 / 网络 / 卷） | [docs/architecture.md](docs/architecture.md) §13.5 + [docker-compose.yml](docker-compose.yml) 的 `【注意】` + [docs/dev-environment.md](docs/dev-environment.md) §8.0d | — | ✅ `test_docker_assets` |
| 改了**日志字段或格式** | [docs/architecture.md](docs/architecture.md) §10.3 字段表；⚠️ **别在 `api.md` 抄一份** | — | ✅ `test_log_json` |
| 改了**端点 / 错误码 / 加删测试** | [README.md](README.md) + [tests/README.md](tests/README.md) + [docs/production-readiness.md](docs/production-readiness.md) 的**用例数** | — | ✅ `test_docs_contract`（决策 49） |
| 改了**阶段进度 / 排期 / 待办归属** | [docs/roadmap.md](docs/roadmap.md)；⚠️ 归属写 roadmap，**编号与现状只写 todos** | stage2 计划与论证 | 🟡 部分（子步编号存在性） |
| **在 `architecture.md` 里写还没实现的东西** | 该节**标题与首段双标** `⬜ 未实现` / `🔴 这是规划`，并写「完成后按实际产物订正」 | — | ✅ `test_doc_sync`（§16 标题必须有未实现标记） |
| 改了**协作约定** | [AGENTS.md](AGENTS.md)（人与 AI 的共同约定）；质量门仍以本文件 §2 为准 | `ai-collaboration.md`（SOP 展开版） | ⚠️ 无 |
| 改了**质量门命令 / 参数** | 只改 [scripts/check.py](scripts/check.py) 的 `GATES` 一处；CI 与各文档只调用它 | — | ✅ `test_ci_runs_gate_script_not_bare_commands` |
| 改了**版本号 / 发版** | 只改 [pyproject.toml](pyproject.toml) 一处 + [CHANGELOG.md](CHANGELOG.md) | — | ✅ `test_openapi_version_comes_from_the_packaging_metadata` |
| **改了 `docs/` 任何文件的正文**（措辞 / 增删章节） | 见 §6.3 —— `docs/` 同时是 **eval 语料**，改完要重建索引 | — | ⚠️ 无（**规划中**） |
| 学到一条跨项目结论或原理 | **不属于本仓库** —— 写进 notes，不要写进 `docs/` | 对，写这里 | — |

### 6.2 哪些地方最容易漂移（按实测排序）

> 排序依据是**本项目真实发生过的漂移次数**，不是猜的。

| # | 位置 | 为什么容易漂 | 现状 |
|---|---|---|---|
| 1 | **计数类**（「共 N 条 ADR / 待办」写在头部 + README 两处） | 一处事实三个副本，改一处必漏两处 | ✅ **已钉**（`test_doc_sync`）。📎 2026-12-01 实测漂过：头部 101 / 实际 102 |
| 2 | **编号类**（待办编号、坑 `K<n>`、ADR 编号） | 删一行/合并一行时**整行被吞**，编号从此不存在而引用还在 | ✅ **已钉**（编号连续 + 引用存在）。📎 2026-12-01 实测漂过：一次编辑吞掉 #36 整行 |
| 3 | **索引类**（`decisions.md` 顶部索引表 ↔ 正文） | 加 ADR 时只写正文，忘了加索引 → 按关键词扫索引的人找不到 | ✅ **已钉**（一一对应） |
| 4 | **状态类**（`roadmap.md` 子步的 ⬜/✅ ↔ `DEVLOG.md` 是否有对应单元） | 做了但没改状态，或改了状态但没记单元 | ⚠️ **未钉**（语义判断，成本高；靠每轮收口 checklist） |
| 5 | **措辞类**（同一事实在两处散文里描述） | 改了一处描述、另一处还是旧说法（📎 2026-11-21 体检抓到 5 处） | 🟡 靠 §6 的「单一真相」原则 + 体检 |
| 6 | **`docs/` ↔ `notes/`** | 跨仓库，**无法守卫**；且 notes 里爱抄表格 | ⚠️ **无守卫**，只能靠 §6.1 开头那条「notes 只写为什么，不抄表格」 |
| 7 | **`architecture.md` 的规划章节** | 写完代码忘了去掉「未实现」标记 → 文档变谎话 | ✅ **已钉**（§16 标题标记） |

⭐ **规律**：**凡是「同一事实有多份副本」的地方，一定漂。**
所以治理方向不是「更仔细」，而是**减少副本**（收敛成单一真相）或**让副本自动同步**（守卫）。

### 6.3 `docs/` 同时是 eval 语料（`15a` 起生效）

`search_docs` 工具检索的语料就是 `docs/*.md`。这带来一个新的耦合：

| 事实 | 后果 |
|---|---|
| 改 `docs/` 正文 → 索引过期 | 改完必须**重建索引**，否则检索到旧内容 |
| `docs/DEVLOG.md` 每次提交都在变 | **不进语料**（否则索引永远过期，且 200+ 条流水是噪音） |
| `docs/todos.md` 里大量「已解决」条目 | 语料价值低（检索会命中过期结论）→ **默认排除**，或只索引未关闭的 |
| eval 里断言「查某词必须命中某条」 | **依赖 `docs/` 的措辞** → 措辞一改 case 就红。⭐ 所以 eval 至少要有一条**不依赖具体措辞**的断言（如断言 `ok=true` + 命中数 > 0） |

⭐ **语料边界先定死**（写进 `15a`/`15d` 的实现，不要边写边商量）：
`docs/*.md` **排除** `DEVLOG.md` 与 `todos.md`，其余全进。
判据：**这个文件进入语料后，会不会因为它频繁变动而让索引长期失效？** 会 → 排除。

---

**单一真相**：一条事实只在一个文件里展开，其它地方只引用编号（`#38` / `决策 28` / `坑 K7` / `1.138`）。
判据：**改一处会不会漏另一处？** 会 → 说明写重复了。

**已经收敛成单一真相的几处**（改的时候别在别处再抄一份）：

| 事实 | 唯一来源 | 谁在读 |
|---|---|---|
| 版本号 | [pyproject.toml](pyproject.toml) | `importlib.metadata`（`/openapi.json` 的 version） |
| 错误码 → HTTP 状态码 | `src/app/errors.py` 的 `_STATUS_BY_CODE` | 异常处理器；`api.md` 与 `test_docs_contract.py` 跟它比 |
| 模型白名单 | `src/app/api/app.py` 的 `KNOWN_MODELS` | `/v1/models*` 与两条 chat 的校验（#48） |
| 镜像索引 | `Dockerfile` 的 `ARG PIP_INDEX_URL` | `uv sync --locked`（必须等于 `uv.lock` 的 registry，决策 60） |
| 用例数 | pytest 实际收集 | `test_docs_contract.py` 拿它比对 README / tests-README / production-readiness |
| 质量门的命令与参数 | [scripts/check.py](scripts/check.py) 的 `GATES` | CI 的每个 step 与各文档的「怎么跑」（决策 63；`ci.yml` 里出现裸命令会红） |

## 7. 安全

- `.env` 不提交；密钥不进代码、日志、commit、响应体。
- 500 响应只回一句人话 + `request_id`，堆栈只进服务端日志。
- 打印 / 探针脚本**只打印白名单字段**，绝不 `print(pydantic 对象)`（`repr` 会吐出全部字段，含密钥）。
- 危险命令先确认再执行：`git reset --hard`、`git clean -fd`、删除 `.venv`、`docker system prune`。

## 8. Pull Request（**可选**，只用于大改动）

> 日常小改动**不需要开 PR** —— 直接推 `main`，`pre-push` hook 会把关（[决策 64](docs/decisions.md)）。
> 只有「跨模块 / 改接口 / 想留评审记录」时才走这条流程。

- 标题与提交信息同规范（Conventional Commits）。⚠️ **标题必须改**：本仓库若用 Squash and merge，**PR 标题会变成 `main` 上的 commit 标题**（📎 PR #5/#6 用了 GitHub 默认的分支名，`main` 历史因此出现两条同名 commit）。
- **正文按 [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md) 填**。模板里每个勾选项都以【判据】开头：
  **勾 = 我按判据判定过（判据不成立也勾，写 N/A）；不勾 = 我没判。** 这样一个框都不会出现「留空是没做还是不需要」的歧义。
- CI（`.github/workflows/ci.yml`）会在 push 与 PR 上跑：`uv sync --locked` → 五道门（每道门一个 step，都调 `scripts/check.py`）。
  **`--locked` 是刻意的**：它断言 `uv.lock` 与 `pyproject.toml` 同步 —— 改了依赖却忘了 `uv lock`，CI 立刻红。

## 9. 许可证

本项目以 [MIT](LICENSE) 分发。提交贡献即表示你同意以同一许可证（MIT）授权该贡献
（inbound = outbound：进来和出去用同一套条款，否则使用时会出现「有一部分代码不能用」的版权空洞）。
