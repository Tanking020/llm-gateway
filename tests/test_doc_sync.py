"""文档之间的交叉引用守卫（#93，2026-12-01 / 决策 49 的扩大覆盖）

为什么需要它：`test_docs_contract.py` 只钉住「码→状态码 / 端点 / 用例数」三类事实。
但**编号类事实**（ADR 条数、待办编号、坑编号）同时存在于**三处**：正文、头部计数、索引/引用表，
靠人同步必然漂移。📎 2026-12-01 实测两次真实漂移：
① 待办头部写「共 101 条」而实际 102 条（编号 1~102 连续）；
② 一次编辑把 #36 整行吞掉，**全靠"条数 102→101"这个巧合被发现**，没有任何测试会红。

判据同决策 49：**「改一处会不会漏另一处」—— 会漏的，就必须让它变红。**

⚠️ 本文件**不检查笔记仓库**（`llm-gateway-notes`）—— 它在工作区之外、不随本仓库发布。
"""

import re
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_DOCS = _ROOT / "docs"
_DECISIONS = _DOCS / "decisions.md"
_TODOS = _DOCS / "todos.md"
_DEVLOG = _DOCS / "DEVLOG.md"
_ROADMAP = _DOCS / "roadmap.md"
_ARCHITECTURE = _DOCS / "architecture.md"
_README = _ROOT / "README.md"
_CONTRIBUTING = _ROOT / "CONTRIBUTING.md"

# 【注意】：扫描面要覆盖「所有可能引用编号的文件」，漏一个就等于留了一个漂移口子。
#   notes/ 不在其中（决策 61：过程笔记独立成库，不随本仓库发布）。
_SCANNED = (_README, _CONTRIBUTING, _ROOT / "AGENTS.md", *sorted(_DOCS.glob("*.md")))


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _adr_numbers() -> list[int]:
    return [int(n) for n in re.findall(r"^## (\d+)\. ", _read(_DECISIONS), re.MULTILINE)]


def _todo_numbers() -> list[int]:
    return [int(n) for n in re.findall(r"^\| (\d+) \|", _read(_TODOS), re.MULTILINE)]


def _pit_numbers() -> list[int]:
    return [int(n) for n in re.findall(r"^\| K(\d+) \|", _read(_DEVLOG), re.MULTILINE)]


# ── 一、计数：正文实际条数 == 头部声明 == README 声明 ──────────────────────────


def test_adr_count_matches_header_and_readme() -> None:
    """ADR 条数同时写在 decisions.md 头部和 README 两处；漏改一处就会说假话"""
    actual = len(_adr_numbers())
    declared = int(re.search(r"共 (\d+) 条", _read(_DECISIONS)).group(1))  # type: ignore[union-attr]
    readme = int(re.search(r"（(\d+) 条 ADR）", _read(_README)).group(1))  # type: ignore[union-attr]
    assert actual == declared, f"decisions.md 头部写「共 {declared} 条」，实际 {actual} 条"
    assert actual == readme, f"README 写「{readme} 条 ADR」，实际 {actual} 条"


def test_todo_count_matches_header_and_readme() -> None:
    """待办条数同上。📎 2026-12-01 这里实际漂过：头部 101 / 实际 102"""
    actual = len(_todo_numbers())
    declared = int(re.search(r"共 (\d+) 条", _read(_TODOS)).group(1))  # type: ignore[union-attr]
    readme = int(re.search(r"完整的 (\d+) 条待办", _read(_README)).group(1))  # type: ignore[union-attr]
    assert actual == declared, f"todos.md 头部写「共 {declared} 条」，实际 {actual} 条"
    assert actual == readme, f"README 写「{readme} 条待办」，实际 {actual} 条"


def test_todo_numbers_are_unique_and_contiguous() -> None:
    """编号**永不重用**，所以它必须是 1..N 的连续整数。

    【注意】：这一条是 2026-12-01 那次事故的直接产物 —— 一次编辑把 #36 整行吞掉，
      `#36` 从此不存在，而所有引用它的地方都还在。条数守卫能抓到「少了一条」，
      本守卫能抓到「少了**哪一条**」。
    """
    nums = _todo_numbers()
    assert len(nums) == len(set(nums)), "待办编号有重复"
    assert sorted(nums) == list(range(1, len(nums) + 1)), (
        f"待办编号不连续，缺失/越界: {sorted(set(range(1, max(nums) + 1)) - set(nums))}"
    )


def test_pitfall_range_matches_header() -> None:
    """DEVLOG §三 的**标题行**写 `K1..KN`，N 必须等于实际最大坑编号

    【注意】：只能读标题行，不能在全文 `re.search` ——
      DEVLOG 的历史条目里**会引用当时的标题**（📎 1.140 写 `K1..K86`、1.175 写 `K1..K93`），
      那是历史记录不是声明。**"声明"与"引用历史"必须区分**，否则守卫会把史实判成漂移。
    """
    actual = max(_pit_numbers())
    heading = next(
        (line for line in _read(_DEVLOG).splitlines() if line.startswith("## 三、踩坑清单")), ""
    )
    assert heading, "DEVLOG.md 里找不到 §三 踩坑清单的标题行"
    match = re.search(r"`K1\.\.K(\d+)`", heading)
    assert match, f"§三 标题行没有 `K1..KN` 声明: {heading}"
    declared = int(match.group(1))
    assert actual == declared, f"DEVLOG 标题写 `K1..K{declared}`，实际最大 K{actual}"


# ── 二、引用：任何编号引用都必须有定义 ────────────────────────────────────────


def test_every_decision_reference_exists() -> None:
    """`决策 N` 必须能指向 decisions.md 里真实存在的一条"""
    defined = set(_adr_numbers())
    for path in _SCANNED:
        for n in {int(x) for x in re.findall(r"决策 (\d+)", _read(path))}:
            assert n in defined, f"{path.name} 引用了「决策 {n}」，decisions.md 里没有这条"


def test_every_pitfall_reference_exists() -> None:
    """`坑 Kn` / `[Kn](DEVLOG.md)` 必须指向真实存在的坑"""
    defined = set(_pit_numbers())
    pattern = r"坑\s*\[?K(\d+)\]?|\[K(\d+)\]\(DEVLOG\.md\)"
    for path in _SCANNED:
        for a, b in re.findall(pattern, _read(path)):
            n = int(a or b)
            assert n in defined, f"{path.name} 引用了「坑 K{n}」，DEVLOG.md 里没有这条"


def test_every_linked_todo_reference_exists() -> None:
    """指回 todos.md 的链接（`[#N](todos.md)` / `[**#N**](todos.md)`）必须真实存在

    【注意】：只校验**带 todos.md 链接**的引用，不校验裸 `#N` ——
      裸 `#` 后面跟数字还可能是外部 issue 编号（如 `litellm #44392`），会误报。
    """
    defined = set(_todo_numbers())
    pattern = r"\[(?:\*\*)?#(\d+)(?:\*\*)?\]\(todos\.md\)"
    for path in _SCANNED:
        for n in {int(x) for x in re.findall(pattern, _read(path))}:
            assert n in defined, f"{path.name} 链接到「#{n}」，todos.md 里没有这条"


def test_contributing_matrix_paths_exist() -> None:
    """CONTRIBUTING §6.1 同步矩阵里每个路径都必须真实存在（反引号或 markdown 链接都算）

    【注意】：矩阵的作用是「照着它改文件」，路径一旦过期，
      照着做的人会建错目录或改不存在的文件 —— 这是最坏的一类文档腐烂（静默失效）。
    """
    text = _read(_CONTRIBUTING)
    start = text.find("### 6.1 同步矩阵")
    end = text.find("### 6.2")
    assert start != -1 and end != -1, "CONTRIBUTING.md 里找不到 §6.1 同步矩阵 / §6.2 分界"
    section = text[start:end]

    candidates: set[str] = set()
    candidates.update(re.findall(r"`([^`\n]+\.(?:md|py|yml|yaml|toml))`", section))
    candidates.update(re.findall(r"\]\(([^)\n]+\.(?:md|py|yml|yaml|toml))\)", section))

    # 【注意】：只校验**带路径**的（含 `/`）。
    #   裸文件名（如正文里顺带提到的 `api.md`）与外部笔记（`ai-collaboration.md`）
    #   不在此目录下，检查它们只会制造误报 —— 误报的守卫最后一定会被关掉。
    missing = sorted(raw for raw in candidates if "/" in raw and not (_ROOT / raw).exists())
    assert not missing, f"§6.1 矩阵引用了不存在的路径: {missing}"


def test_decisions_index_covers_every_adr() -> None:
    """decisions.md 顶部索引表必须与正文条目**一一对应**（多一条是悬空锚点，少一条是查不到）

    【注意】：这是「同一事实两处」的典型 —— 正文写一条 ADR 时要同时把它加进索引表。
      📎 索引表漏行不会导致任何报错，只会让人「按关键词扫索引」时找不到那条决策。
    """
    body = set(_adr_numbers())
    index = {int(n) for n in re.findall(r"^\| \[(\d+)\]\(#", _read(_DECISIONS), re.MULTILINE)}
    assert index == body, (
        f"索引表与正文不一致 —— 索引多出: {sorted(index - body)}；"
        f"正文有但索引缺: {sorted(body - index)}"
    )


# ── 三、路线图：子步编号不得与 architecture 的规划节脱节 ──────────────────────


@pytest.mark.parametrize("step", ["15-0", "15a", "15b", "15c", "15d", "15f"])
def test_roadmap_step_appears_in_summary_tables(step: str) -> None:
    """roadmap 里每次提到子步，都要在「步骤表」和「待办归属表」两处口径一致

    【注意】：这里只断言步骤"在文件里出现"，不断言措辞 —— 措辞会改，
      但**编号不该悄悄消失**（📎 砍掉 `15e` 时若不清理，会留下悬空引用）。
    """
    assert step in _read(_ROADMAP), f"roadmap.md 里找不到子步 {step}"


def test_roadmap_step_table_is_contiguous() -> None:
    """步骤表从 `15-0` 到 `15f` 必须**行序正确且中间无空行/重复行**

    【注意】：markdown 表格中间一旦出现空行，表格会被**截断**，后半截渲染成纯文本 ——
      不报任何错，只是"看不见"。📎 2026-12-01 实测踩过两次：一次 15f 重复两行，
      一次 15e 那一行被误清空，表格在 15d 处断掉。这类损坏只能靠结构断言发现。
    """
    lines = _read(_ROADMAP).splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("| **15-0**")), None)
    assert start is not None, "roadmap.md 里找不到步骤表的 `15-0` 行"

    rows: list[str] = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        rows.append(line)

    labels = [re.split(r"\|", row)[1].strip().strip("*~ ") for row in rows]
    expected = ["15-0", "15a", "15b", "15c", "15d", "15e", "15f"]
    assert labels == expected, f"步骤表行序/连续性不对，实际: {labels}"


def test_cut_step_has_no_open_reference() -> None:
    """已砍掉的 `15e` 只能以"已砍"的形态出现，不能再被当成待做项引用"""
    roadmap = _read(_ROADMAP)
    for line in roadmap.splitlines():
        if "15e" in line and line.startswith("|"):
            assert ("砍" in line) or ("~~" in line), f"15e 已砍，但这一行仍像待做项: {line[:80]}"


# ── 四、architecture 的规划标记 ───────────────────────────────────────────────


def test_planned_section_is_marked_unimplemented() -> None:
    """`architecture.md §16` 是**规划**，标题必须带「未实现」标记

    【注意】：architecture.md 的契约是「每张图都能在代码里对上」。
      规划一旦不标注就会变成谎话 —— 见 CONTRIBUTING §6「写还没实现的东西」那一行。
    """
    assert re.search(r"^## 16\. .*未实现", _read(_ARCHITECTURE), re.MULTILINE), (
        "architecture.md §16 标题必须带「⬜ 未实现」，完成后再去掉这个标记"
    )
