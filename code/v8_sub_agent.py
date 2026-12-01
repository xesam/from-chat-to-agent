"""
v8: Sub-agent（子 Agent）

在 v3 AgentLoop 的基础上只新增一项能力：把一个 Agent 包装成另一个 Agent 的工具。
- 子 Agent 就是另一个 AgentLoop 实例，有自己的 system prompt、工具和消息历史
- 主 Agent 通过 delegate_research 工具把任务交给子 Agent，只拿回子 Agent 的最终回答
- 子 Agent 读文档产生的大量中间内容，不会进入主 Agent 的消息历史

运行方式：
  python code/v8_sub_agent.py
"""

from dotenv import load_dotenv

from v3_agent_loop import AgentLoop
from v7_context_management import list_docs, read_doc, tools as doc_tools

load_dotenv()


# ── 1. 子 Agent：负责阅读文档的调研助手 ────────────────────────────────
SUB_AGENT_PROMPT = """你是资料调研助手，负责阅读本项目的文档并回答调研问题。
只依据读到的文档内容作答。主 Agent 只能看到你的最终回答，看不到你读过的原文，
所以最终回答要直接给出结论，控制在 300 字以内。"""


def delegate_research(task: str) -> str:
    """把调研任务交给一个新的子 Agent，只返回它的最终回答"""
    chars_read = 0  # 子 Agent 读到的原文总字符数，用来和交回的结果做对比

    def read_doc_and_count(filename: str) -> str:
        nonlocal chars_read
        content = read_doc(filename)
        chars_read += len(content)
        print(f"  [子 Agent] 读取 {filename}（{len(content)} 字符）")
        return content

    # 每次委派都新建一个子 Agent：它从空历史开始，看不到主 Agent 的对话
    sub_agent = AgentLoop(
        tools=doc_tools,
        functions={"list_docs": list_docs, "read_doc": read_doc_and_count},
        system_prompt=SUB_AGENT_PROMPT
    )

    print(f"  [子 Agent] 收到任务：{task}")
    result = sub_agent.run(task)
    print(f"  [子 Agent] 完成：读取原文 {chars_read} 字符，交回主 Agent {len(result)} 字符")
    return result


# ── 2. 主 Agent：只有一个工具，就是委派给子 Agent ─────────────────────
MAIN_AGENT_PROMPT = """你是这个 AI Agent 教学项目的学习助手，回答要简洁。
需要查阅项目文档时，调用 delegate_research 把调研任务交给子 Agent。
子 Agent 看不到我们的对话，所以交给它的任务描述要完整：写清楚要查哪些内容、需要什么结论。"""

FUNCTIONS = {
    "delegate_research": delegate_research,
}

tools = [
    {
        "name": "delegate_research",
        "description": "把需要查阅项目文档的调研任务交给子 Agent。子 Agent 会自己读文档，只返回调研结论",
        "parameters": {
            "task": {
                "type": "str",
                "description": "交给子 Agent 的完整任务描述，写清楚要查什么、需要什么结论",
                "required": True
            }
        }
    }
]


# ── 3. 演示 ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main_agent = AgentLoop(
        tools=tools,
        functions=FUNCTIONS,
        system_prompt=MAIN_AGENT_PROMPT,
        verbose=True
    )

    question = "第 2、3、7 章分别解决了什么问题？请用表格对比。"
    answer = main_agent.run(question)
    print(f"\n[最终答案]\n{answer}")
