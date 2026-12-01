"""
v8: 上下文管理

在 v4 AgentLoop 的基础上只新增一项能力：对话历史接近上下文预算时，自动压缩旧消息。
- 对话历史跨多次 run() 保留（v4 每次 run() 都从空历史开始）
- 用 API 返回的 token 用量判断历史是否超出预算
- 超出预算时，把较早的消息压缩成一段摘要，放进 system prompt；最近几条消息原样保留

运行方式：
  python code/v8_context_management.py            # 摘要压缩（默认）
  python code/v8_context_management.py truncate   # 直接丢弃旧消息，用来对比效果
"""

import sys
from pathlib import Path
from typing import Dict, Callable, Optional, List
from dotenv import load_dotenv

from v3_with_functions import extract_tool_call
from v4_agent_loop import AgentLoop

load_dotenv()


SUMMARY_PROMPT = """你负责压缩对话历史。请把下面的旧对话（如果有已有摘要，也一并合并）整理成一份新的摘要，供后续对话继续使用。

必须保留：
- 用户的身份信息、偏好和明确提出的要求
- 已经确认的事实、数据和结论
- 调用过哪些工具、传了什么参数、得到的结论（只记结论，不要照抄原文）
- 尚未完成的事项

只写对话里实际发生的事。不要推测，不要补充对话中没有出现的列表、文件或结论。直接输出摘要正文，不要加开场白。"""


class ContextManagedAgentLoop(AgentLoop):
    """
    带上下文管理的 Agent 循环

    基于 v4 的 AgentLoop，增加：
    - self.history：跨多次 run() 保留的对话历史（不含 system 消息）
    - 每次请求后记录 token 用量，超出 context_budget 时压缩旧消息
    - 两种压缩策略：summarize（摘要）和 truncate（直接丢弃）
    """

    def __init__(
        self,
        tools: List[dict],
        functions: Dict[str, Callable],
        system_prompt: Optional[str] = None,
        context_budget: int = 3000,
        keep_recent: int = 4,
        strategy: str = "summarize",
        **kwargs
    ):
        super().__init__(tools, functions, system_prompt=system_prompt, **kwargs)
        self.context_budget = context_budget  # 历史超过这个 token 数就压缩
        self.keep_recent = keep_recent        # 压缩时至少原样保留最近几条消息
        self.strategy = strategy
        self.history: List[dict] = []
        self.turn_starts: List[int] = []      # 每次用户提问在 history 中的位置
        self.summary = ""                     # 被压缩掉的旧消息的摘要
        self.last_total_tokens = 0            # 上一次请求的 total_tokens，近似当前历史大小

    def _build_system_prompt(self) -> str:
        """system prompt = 基础提示 + 工具描述 + 旧对话摘要"""
        parts = []
        if self.user_system_prompt:
            parts.append(self.user_system_prompt)
        parts.append(self.tools_prompt)
        if self.summary:
            parts.append(f"## 之前对话的摘要\n\n更早的对话已被压缩，以下是摘要：\n\n{self.summary}")
        return "\n\n".join(parts)

    def run(self, user_message: str) -> str:
        """运行一轮用户对话。与 v4 不同，历史会保留到下一次 run()。"""
        self.turn_starts.append(len(self.history))
        self.history.append({"role": "user", "content": user_message})

        for iteration in range(self.max_iterations):
            # 新增：发请求前检查历史是否超出预算
            if self.last_total_tokens > self.context_budget:
                self._compress()

            messages = [{"role": "system", "content": self._build_system_prompt()}] + self.history

            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=messages
            )

            # 新增：记录这次请求的 token 用量
            self.last_total_tokens = response.usage.total_tokens
            if self.verbose:
                print(f"[上下文] 本次请求 {response.usage.prompt_tokens} 个输入 token，"
                      f"历史 {len(self.history)} 条消息，预算 {self.context_budget}")

            content = response.choices[0].message.content
            self.history.append({"role": "assistant", "content": content})

            tool_call = extract_tool_call(content)
            if tool_call is None:
                return content

            tool_name = tool_call["tool"]
            tool_args = tool_call["args"]

            if self.verbose:
                print(f"[AgentLoop] 迭代 {iteration + 1}: 调用 {tool_name}({tool_args})")

            if tool_name not in self.functions:
                result = f"错误：未找到工具函数 {tool_name}"
            else:
                try:
                    result = self.functions[tool_name](**tool_args)
                except Exception as e:
                    result = f"错误：工具执行失败 - {str(e)}"

            self.history.append({
                "role": "user",
                "content": f"工具 {tool_name} 的执行结果：\n{result}\n\n请根据这个结果继续回答用户的问题。"
            })

        return f"错误：超过最大迭代次数（{self.max_iterations}），任务未完成"

    def _split_point(self) -> int:
        """
        计算保留区的起点：从某一次用户提问开始，且保留的消息不少于 keep_recent 条。

        只在用户提问处切分，是因为一次提问往往对应好几条消息（提问、工具调用、
        工具结果、回答）。如果从中间切开，保留区的第一条可能是没有提问的回复，
        或者没有对应调用的工具结果。
        """
        for start in self.turn_starts:
            if len(self.history) - start <= self.keep_recent:
                return start
        return self.turn_starts[-1] if self.turn_starts else 0

    def _compress(self):
        """把保留区之前的旧消息压缩掉"""
        split = self._split_point()
        if split == 0:
            if self.verbose:
                print("[上下文] 超出预算，但没有可压缩的旧消息")
            return

        old_messages = self.history[:split]
        self.history = self.history[split:]
        self.turn_starts = [start - split for start in self.turn_starts if start >= split]

        if self.strategy == "truncate":
            if self.verbose:
                print(f"[上下文] 超出预算，丢弃最早的 {len(old_messages)} 条消息")
        else:
            self.summary = self._summarize(old_messages)
            if self.verbose:
                print(f"[上下文] 超出预算，把最早的 {len(old_messages)} 条消息压缩成摘要：")
                print(f"{self.summary}\n[上下文] 摘要结束")

        # 历史已经变短，下一次请求后会重新得到准确的 token 用量
        self.last_total_tokens = 0

    def _summarize(self, old_messages: List[dict]) -> str:
        """单独请求一次模型，把旧消息（连同之前的摘要）合并成新摘要"""
        transcript = "\n\n".join(f"[{m['role']}] {m['content']}" for m in old_messages)
        if self.summary:
            transcript = f"[已有摘要]\n{self.summary}\n\n[需要压缩的旧对话]\n{transcript}"

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[
                {"role": "system", "content": SUMMARY_PROMPT},
                {"role": "user", "content": transcript}
            ]
        )
        return response.choices[0].message.content


# ── 1. 定义工具函数：读取本项目的文档 ──────────────────────────────────
DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"
MAX_DOC_CHARS = 3000


def list_docs() -> str:
    """列出 docs 目录下的文档"""
    return "\n".join(sorted(p.name for p in DOCS_DIR.glob("*.md")))


def read_doc(filename: str) -> str:
    """读取 docs 目录下的一篇文档"""
    path = (DOCS_DIR / filename).resolve()
    if path.parent != DOCS_DIR or not path.is_file():
        return f"错误：找不到文档 {filename}，可以先调用 list_docs 查看文档列表"
    text = path.read_text(encoding="utf-8")
    if len(text) > MAX_DOC_CHARS:
        text = text[:MAX_DOC_CHARS] + f"\n...[内容已截断，仅显示前{MAX_DOC_CHARS}字符]"
    return text


# ── 2. 工具注册 ────────────────────────────────────────────────────────
FUNCTIONS = {
    "list_docs": list_docs,
    "read_doc": read_doc,
}

tools = [
    {
        "name": "list_docs",
        "description": "列出本项目 docs 目录下的所有文档文件名",
        "parameters": {}
    },
    {
        "name": "read_doc",
        "description": "读取本项目 docs 目录下的一篇文档",
        "parameters": {
            "filename": {
                "type": "str",
                "description": "文档文件名，如 '01-api-basics.md'",
                "required": True
            }
        }
    }
]


# ── 3. 多轮对话演示 ────────────────────────────────────────────────────
if __name__ == "__main__":
    strategy = sys.argv[1] if len(sys.argv) > 1 else "summarize"
    if strategy not in ("summarize", "truncate"):
        print("用法：python code/v8_context_management.py [summarize|truncate]")
        sys.exit(1)

    agent = ContextManagedAgentLoop(
        tools=tools,
        functions=FUNCTIONS,
        system_prompt="你是这个 AI Agent 教学项目的学习助手，回答要简洁。",
        context_budget=3000,  # 故意设得很小，让演示中很快触发压缩
        keep_recent=4,
        strategy=strategy,
        verbose=True
    )

    conversation = [
        "我叫小明，正在学习这个项目。之后回答我的时候，请尽量用表格总结。",
        "读一下 01-api-basics.md，告诉我 v2 是怎么让模型记住对话的。",
        "再读一下 02-function-calling.md，告诉我模型是怎么调用工具的。",
        "再读一下 03-agent-loop.md，告诉我 Agent 循环什么时候停止。",
        "我叫什么名字？我希望你用什么格式回答？我们前面读过哪几篇文档？",
    ]

    print(f"压缩策略：{strategy}")
    for user_message in conversation:
        print("\n" + "=" * 50)
        print(f"用户：{user_message}")
        reply = agent.run(user_message)
        print(f"\n助手：{reply}")
