"""
v9: 最小编码 Agent

在 v3 AgentLoop 的基础上，给 Agent 配上编码用的工具，并在有风险的操作前让人确认：
- 读操作（list_files、read_file）直接执行
- 写操作（edit_file）和执行命令（run_command）先展示要做什么，用户输入 y 才执行
- 所有操作都限制在示例项目目录 examples/buggy_project/ 内

运行方式：
  python code/v9_coding_agent.py

演示会修改 examples/buggy_project/calc.py，运行后可以用下面的命令还原：
  git checkout examples/buggy_project
"""

import shlex
import subprocess
import sys
from pathlib import Path

from v3_agent_loop import AgentLoop

WORKSPACE = Path(__file__).resolve().parent.parent / "examples" / "buggy_project"
MAX_OUTPUT_CHARS = 3000


# ── 1. 人工确认 ────────────────────────────────────────────────────────
# 用户拒绝时返回给模型的文字。要明确告诉模型"停下来"，否则模型会把拒绝当成普通失败，换个写法反复重试
REJECTED = "用户拒绝了这个操作。不要重试，也不要换一种写法再做同样的事。请停下来，向用户说明你想做什么、为什么，然后等待用户的指示。"


def confirm(action: str) -> bool:
    """展示要执行的操作，由用户决定是否允许"""
    print(f"\n[需要确认] {action}")
    answer = input("允许执行吗？(y/n) ").strip().lower()
    return answer == "y"


def resolve_path(path: str) -> Path:
    """把相对路径解析到工作目录下，不允许访问工作目录以外的文件"""
    full_path = (WORKSPACE / path).resolve()
    if not full_path.is_relative_to(WORKSPACE):
        raise ValueError(f"不允许访问工作目录以外的路径：{path}")
    return full_path


# ── 2. 读操作：直接执行 ────────────────────────────────────────────────
def list_files() -> str:
    """列出工作目录下的所有文件"""
    files = [
        str(p.relative_to(WORKSPACE))
        for p in sorted(WORKSPACE.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    ]
    return "\n".join(files)


def read_file(path: str) -> str:
    """读取一个文件的全部内容"""
    return resolve_path(path).read_text(encoding="utf-8")


# ── 3. 写操作和执行命令：先确认再执行 ──────────────────────────────────
def edit_file(path: str, old_str: str, new_str: str) -> str:
    """把文件中的 old_str 替换成 new_str。old_str 必须在文件中恰好出现一次"""
    full_path = resolve_path(path)
    content = full_path.read_text(encoding="utf-8")

    count = content.count(old_str)
    if count == 0:
        return f"错误：在 {path} 中找不到 old_str，请先用 read_file 查看文件的准确内容"
    if count > 1:
        return f"错误：old_str 在 {path} 中出现了 {count} 次，请包含更多上下文，让它只匹配一处"

    if not confirm(f"修改文件 {path}\n--- 原内容 ---\n{old_str}\n--- 新内容 ---\n{new_str}"):
        return REJECTED

    full_path.write_text(content.replace(old_str, new_str), encoding="utf-8")
    return f"已修改 {path}"


def run_command(command: str) -> str:
    """在工作目录下执行一条命令，返回退出码和输出"""
    if not confirm(f"执行命令：{command}"):
        return REJECTED

    args = shlex.split(command)
    # 模型通常会写 python，这里换成当前正在运行的 Python，保证用的是同一个虚拟环境
    if args and args[0] in ("python", "python3"):
        args[0] = sys.executable

    try:
        result = subprocess.run(args, cwd=WORKSPACE, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return "错误：命令执行超过 30 秒，已终止"

    # 报错信息通常在输出末尾，所以截断时保留最后一段
    output = result.stdout + result.stderr
    if len(output) > MAX_OUTPUT_CHARS:
        output = f"...[前面的输出已截断，仅显示最后{MAX_OUTPUT_CHARS}字符]\n" + output[-MAX_OUTPUT_CHARS:]
    return f"退出码：{result.returncode}\n{output}"


# ── 4. 工具注册 ────────────────────────────────────────────────────────
FUNCTIONS = {
    "list_files": list_files,
    "read_file": read_file,
    "edit_file": edit_file,
    "run_command": run_command,
}

tools = [
    {
        "name": "list_files",
        "description": "列出项目中的所有文件",
        "parameters": {}
    },
    {
        "name": "read_file",
        "description": "读取一个文件的全部内容",
        "parameters": {
            "path": {"type": "str", "description": "相对于项目根目录的文件路径，如 'calc.py'", "required": True}
        }
    },
    {
        "name": "edit_file",
        "description": "把文件中的一段文字替换成新文字。old_str 必须和文件内容完全一致（包括缩进），并且在文件中只出现一次",
        "parameters": {
            "path": {"type": "str", "description": "相对于项目根目录的文件路径", "required": True},
            "old_str": {"type": "str", "description": "要被替换的原文", "required": True},
            "new_str": {"type": "str", "description": "替换后的新文字", "required": True}
        }
    },
    {
        "name": "run_command",
        "description": "在项目根目录执行一条命令，比如运行测试，返回退出码和输出",
        "parameters": {
            "command": {"type": "str", "description": "要执行的命令，如 'python test_calc.py'", "required": True}
        }
    }
]

SYSTEM_PROMPT = """你是一个编码助手，负责修复一个小型 Python 项目中的问题。
修复问题时按这个顺序进行：
1. 运行测试，确认失败的现象
2. 阅读相关代码，找到原因
3. 用 edit_file 做最小的修改
4. 重新运行测试，确认通过
运行测试的命令是：python test_calc.py"""


# ── 5. 演示 ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    agent = AgentLoop(
        tools=tools,
        functions=FUNCTIONS,
        system_prompt=SYSTEM_PROMPT,
        max_iterations=15,
        verbose=True
    )

    print(f"工作目录：{WORKSPACE}")
    answer = agent.run("运行测试，找出失败的原因并修复。")
    print(f"\n[最终答案]\n{answer}")
