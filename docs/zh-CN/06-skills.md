# 第六章：Skill 机制

简体中文 | [English](../en/06-skills.md)

## 本章目标

- [ ] 理解 Skill 机制解决的问题
- [ ] 掌握 Skill 文件的定义格式
- [ ] 理解运行时动态激活的实现原理
- [ ] 理解与工具（Tool）的关键区别

---

## 0. 这一章也不是在调用“平台自带 Skills”

这里的 Skill 不是某个厂商产品里已经做好的原生能力。

本项目里的 Skill，仍然是我们在现有框架上手工实现出来的一层抽象：

- 底层还是最基础的对话 API
- 工具调用还是前面已经实现的 Function Calling
- Agent 循环还是我们自己写的 `Agent`

这一章新增的，只是：

**把一组可复用的行为说明，整理成 Markdown 文件，并在运行时动态加载。**

所以你看到的 Skill 机制，本质上是在演示“行为策略也可以模块化”，而不是依赖原生平台特性。

---

## 1. 问题：工具越多，Agent 越难用

随着 Agent 能力增长，工具列表会膨胀：

```python
tools = [
    {"name": "fetch_webpage", ...},
    {"name": "search_web", ...},
    {"name": "read_file", ...},
    {"name": "run_code", ...},
    {"name": "query_db", ...},
    # ... 越来越多
]
```

工具多了之后出现两个问题：
1. **系统提示变长**：所有工具描述都塞进 system prompt，模型难以聚焦
2. **行为难以定制**：工具只定义"能做什么"，不定义"怎么做、以什么风格"

### 本项目里的 Skill，和业界原生能力有什么区别？

在一些实际产品里，Skills 可能是平台直接支持的能力单元，系统会帮你处理激活、权限、界面展示，甚至和其他能力自动联动。

但在这个项目里，Skill 只是一个我们自己定义出来的约定：

- 用 Markdown 文件保存说明
- 用 frontmatter 保存元数据
- 用 `SkillManager` 扫描、加载和激活
- 再把激活后的指令手动注入系统提示

所以这里学到的重点不是“会用某个平台的 Skills 功能”，而是：

**如果平台没有内置 Skill 系统，你也可以自己在 Agent 框架上做一层行为模块化。**

---

## 2. Skill vs Tool：两种不同层次的能力

| | Tool（工具）| Skill（技能）|
|---|---|---|
| **定义** | 单个函数，做一件事 | 行为模式，包含策略和风格 |
| **内容** | 函数签名 + 描述 | 系统指令 + 工具组合 + 输出格式 |
| **粒度** | 原子操作 | 组合任务 |
| **项目示例** | `fetch_webpage(url)` | `web_summarizer`（调用 fetch_webpage + 按特定格式输出）|

**具体对比**：

- **Tool: fetch_webpage**
  ```python
  def fetch_webpage(url: str) -> str:
      """抓取网页内容并提取纯文本"""
      # 返回页面标题和正文
  ```
  → 只负责"拿到网页内容"这一件事

- **Skill: web_summarizer**
  ```markdown
  你现在是一个网页总结专家。当用户提供 URL 时：
  1. 使用 fetch_webpage 工具获取内容
  2. 提取核心观点（3-5 个）
  3. 按以下格式输出：...
  ```
  → 定义了"怎么用 fetch_webpage"+"输出什么格式"+"什么风格"

**类比**：Tool 是锤子、螺丝刀；Skill 是"装修"（知道什么时候用锤子，什么时候用螺丝刀，按什么顺序）。

---

## 3. Skill 文件格式

Skill 是一个 Markdown 文件，包含 frontmatter 元数据和指令正文：

```markdown
---
name: web_summarizer
description: 总结网页内容的专家
tools:
  - fetch_webpage
---

# 指令正文

你现在是一个网页总结专家。当用户提供 URL 时：

1. 使用 fetch_webpage 工具获取内容
2. 提取核心观点（3-5 个）
3. 按以下格式输出：

## 输出格式
...
```

**frontmatter 字段说明**：
- `name`：Skill 唯一名称，Agent 激活时用这个名字
- `description`：一句话描述，Agent 看到这个决定激活哪个 Skill
- `tools`：该 Skill 依赖的工具列表（需要在 Agent 中注册）

---

## 4. Skill 的生命周期：从文件到激活

一个 Skill 从"磁盘上的 Markdown 文件"变成"影响 LLM 行为的活跃指令"，经历四个阶段：

```mermaid
flowchart TD
    subgraph 启动["① 启动时 · 自动 · 一次性"]
        F["skills/*.md"] -->|"加载到内存<br/>（全部 Skill）"| M["SkillManager.skills"]
    end

    subgraph 运行["② 运行时 · 按需 · 可多次触发"]
        M -->|"list_skills<br/>只暴露 name + description"| R["LLM"]
        R -->|"activate_skill"| A["active_skills"]
        A -->|"注入到提示词<br/>（仅激活的）"| P["系统提示"]
        P -->|"下一轮迭代"| R
    end

    style M fill:#dbeafe,stroke:#3b82f6
    style A fill:#fef3c7,stroke:#f59e0b
    style P fill:#dcfce7,stroke:#22c55e
```

> **核心认知：Skill 不是一次性加载到提示词中的。**
>
> 启动时，所有 `.md` 文件被加载进**内存**（`SkillManager.skills` 字典），但此时系统提示里一条 Skill 指令都没有。只有当 LLM 在对话中调用 `activate_skill` 之后，被选中的 Skill 指令才被拼接进 `messages[0]`。
>
> 也就是说：**加载到内存 ≠ 注入到提示词。** 中间隔着「激活」这一步，而这正是运行时按需完成的——这就是"动态"二字的含义。

### 阶段一：发现（启动时，自动）

`SkillManager` 初始化时扫描 `skills/` 目录下所有 `.md` 文件。无需注册、无需配置——把文件丢进目录，重启 Agent 即可生效。

### 阶段二：加载（启动时，自动）

`Skill.from_file()` 解析每个文件：

- frontmatter（`---` 之间的 YAML）→ 提取 `name`、`description`、`tools`
- 正文（`---` 之后的内容）→ 作为指令正文 `instructions`

解析结果以 `name` 为键存入 `SkillManager.skills` 字典。此时所有 Skill 都"已加载、待激活"——但**还没有任何指令进入系统提示**。

### 阶段三：激活（运行时，按需）

对话过程中，LLM 先通过 `list_skills` 工具看到所有已加载 Skill 的名称和描述（仅 name + description，不含指令正文），再调用 `activate_skill("web_summarizer")`。`SkillManager` 把该名称加入 `active_skills` 列表。

### 阶段四：注入与生效（同轮，立即）

激活后，`_build_system_prompt()` 把**所有激活 Skill 的指令**拼进系统提示，立即重写 `messages[0]`。下一轮迭代 LLM 就能看到新指令，无需重新发起对话。

整条链路——**文件 → 内存 → 激活 → 注入 → 生效**——后三个阶段全部发生在运行时。下一节的架构图展示了这些组件之间的协作关系。

---

## 5. 架构：三层关系

```mermaid
graph TD
    U[用户] --> A[SkillEnabledAgentLoop]
    A --> SM[SkillManager]
    SM --> S1[web_summarizer.md]
    SM --> S2[code_explainer.md]
    A --> F[Function Calling v2]
    F --> T1[fetch_webpage]
    F --> T2[activate_skill 内置]
    F --> T3[list_skills 内置]

    style A fill:#fef9c3
    style SM fill:#dbeafe
    style F fill:#dcfce7
```

`SkillEnabledAgentLoop` 继承 v3 的 `AgentLoop`，添加了：
1. `SkillManager`：扫描 `skills/` 目录，管理激活状态
2. 两个内置工具：`list_skills`、`activate_skill`
3. 覆盖 `run()` 方法：每次调用 `activate_skill` 后立即更新系统提示

---

## 6. v6 代码讲解

上一节概述了 Skill 的四个生命周期阶段，下面看每个阶段对应的代码实现。

完整代码在 `code/v6_agent_with_skills.py`，运行方式：
```bash
python code/v6_agent_with_skills.py
```

### Skill 类：从文件加载

```python
class Skill:
    @classmethod
    def from_file(cls, file_path: str) -> 'Skill':
        """从 Markdown 文件加载 Skill"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 解析 frontmatter（--- 之间的 YAML）
        parts = content.split('---', 2)
        frontmatter = yaml.safe_load(parts[1])
        instructions = parts[2].strip()

        return cls(
            name=frontmatter['name'],
            description=frontmatter['description'],
            instructions=instructions,
            tools=frontmatter.get('tools', [])
        )
```

### SkillManager：发现和激活

```python
class SkillManager:
    def __init__(self, skills_dir):
        self.skills = {}
        self.active_skills = []
        self._discover_skills()  # 自动扫描目录

    def activate_skill(self, skill_name: str):
        """激活一个 Skill"""
        self.active_skills.append(skill_name)

    def get_active_instructions(self) -> str:
        """拼接所有激活 Skill 的指令，注入到系统提示"""
        return "\n\n---\n\n".join(
            skill.instructions for skill in self.active_skills
        )
```

### SkillEnabledAgentLoop：关键设计——Skill 激活后立即更新系统提示

这是 v6 最重要的设计：Skill 被激活后，Agent 立即重建 `messages[0]`（系统消息），让新指令在**同轮对话**内生效，不需要重新发起请求：

```python
# 每次调用工具后检查是否激活了 Skill
if tool_name == "activate_skill":
    # 重建系统提示，注入新激活的 Skill 指令
    messages[0] = {
        "role": "system",
        "content": self._build_system_prompt()
    }
    # 下一次迭代 LLM 就能看到新指令了
```

#### 为什么必须立即更新系统提示？

Skill 被激活后，如果不立即重建 `messages[0]`，会发生什么？

**场景**：用户说"激活 web_summarizer 并总结 example.com"

```
不立即更新的后果：
1. LLM 调用 activate_skill("web_summarizer")
2. SkillManager 标记 Skill 已激活
3. 但 messages[0] 还是旧的系统提示（没有 web_summarizer 指令）
4. LLM 下一次迭代看到的系统提示仍然没有 Skill 指令
5. LLM 不知道该按什么格式输出，直接返回普通总结

立即更新的结果：
1. LLM 调用 activate_skill("web_summarizer")
2. SkillManager 标记 Skill 已激活
3. 立即重建 messages[0]，注入 web_summarizer 指令
4. LLM 下一次迭代就能看到新指令
5. LLM 按 Skill 要求的格式输出摘要
```

这就是为什么 v6 在每次 `activate_skill` 后都立即更新 `messages[0]`。



#### 为什么这里是整体重写 `run()`，而不是小改一下？

前面 v4、v5 都做到了"完全不改 v3 的 `AgentLoop`，直接拿来用"。到了 v6，可以看到 `SkillEnabledAgentLoop.run()` 几乎把 v3 循环体重写了一遍。原因是：

v3 的 `run()` 把「构造 messages」和「循环」写在同一个方法里，`messages[0]` 在进入循环前就定死了，循环内部没有留出任何可以替换系统消息的切入点。而 v6 恰恰需要在**循环中途**换掉 `messages[0]`。

所以这不是 v6 想多写代码，而是 v3 当初没有为"运行时改系统提示"预留扩展点。这也是一个真实的工程经验：

**一个类能不能被干净地扩展，取决于它当初有没有在正确的位置留出接缝。**

如果 v3 一开始就把「构造系统消息」抽成一个可覆盖的方法，v6 就只需要覆盖那一个方法。你可以把这当作一个练习：试着改造 v3，让 v6 不必重写整个 `run()`。

完整的系统提示构建：

```python
def _build_system_prompt(self, base_prompt=None) -> str:
    parts = []
    if base_prompt:
        parts.append(base_prompt)
    # 追加所有激活 Skill 的指令
    skill_instructions = self.skill_manager.get_active_instructions()
    if skill_instructions:
        parts.append("# 激活的 Skills\n\n" + skill_instructions)
    # 最后加工具描述
    parts.append(self.tools_prompt)
    return "\n\n".join(parts)
```

---

## 7. 执行流程：激活 Skill 并完成任务

以"激活 web_summarizer 并总结网页"为例：

```mermaid
sequenceDiagram
    participant U as 用户
    participant A as SkillEnabledAgentLoop
    participant SM as SkillManager
    participant LLM as LLM

    U->>A: "激活 web_summarizer 并总结 example.com"
    A->>LLM: system[工具描述] + user[原始请求]
    LLM-->>A: 调用 activate_skill("web_summarizer")
    A->>SM: activate_skill("web_summarizer")
    SM-->>A: 激活成功
    Note over A: 重建 messages[0]，<br/>注入 web_summarizer 指令
    A->>LLM: system[工具描述+Skill指令] + 历史 + 继续
    LLM-->>A: 调用 fetch_webpage("https://example.com")
    A->>A: 执行 fetch_webpage 获取内容
    A->>LLM: 工具结果 + 继续
    LLM-->>A: 按 web_summarizer 格式输出摘要
    A-->>U: 最终摘要
```

---

## 8. 如何添加新 Skill

只需在 `skills/` 目录创建一个 `.md` 文件：

```markdown
---
name: translator
description: 专业翻译助手，支持中英日韩互译
tools: []
---

# 翻译 Skill

你现在是一个专业翻译。翻译时：
- 保持原文语气和风格
- 专业术语优先使用行业标准译法
- 输出格式：原文 / 译文 对照

## 输出格式

**原文**：[原文]
**译文**：[译文]
**备注**：[如有特殊处理说明]
```

重启 Agent 后该 Skill 自动可用，无需修改任何代码。

---

## 9. 与 MCP 的对比

| | MCP（v5）| Skill（v6）|
|---|---|---|
| **扩展的是** | 工具（能做什么）| 行为（怎么做）|
| **定义方式** | Server 进程 | Markdown 文件 |
| **运行位置** | 独立进程 | Agent 内存 |
| **适合场景** | 集成外部系统 | 定制 Agent 行为 |

两者可以组合：MCP 提供工具，Skill 定义使用这些工具的策略。

---

## 10. 常见问题

**Q: Skill 指令会使系统提示变得很长吗？**
A: 只有激活的 Skill 才会注入，未激活的不占用上下文。合理设计下不会有问题。

**Q: 可以同时激活多个 Skill 吗？**
A: 可以，`SkillManager` 维护一个 `active_skills` 列表，所有激活的 Skill 指令都会拼接进系统提示。

**Q: Skill 之间有冲突怎么办？**
A: 应避免同时激活职责重叠的 Skill。可以在 `activate_skill` 里加互斥逻辑，或让 LLM 自己判断。

**Q: Skill 能调用其他 Skill 吗？**
A: 不直接支持。但 LLM 在一次对话里可以连续调用 `activate_skill` 激活多个 Skill，实现类似效果。

---

## 11. 总结：迭代演进路线

| 版本 | 核心概念 | 复用自 | 新增内容 |
|------|----------|--------|---------|
| v2 | Function Calling | v1.2 | `extract_tool_call`、`build_tools_prompt` |
| v3 | Agent 循环 | v2 | 多轮循环、`AgentLoop` 类 |
| v4 | 真实应用 | v3 | `fetch_webpage` 工具 |
| v5 | MCP 集成 | v3 | `MCPClient` 适配器 |
| v6 | Skill 机制 | v3 | `SkillManager`、`SkillEnabledAgentLoop` |

每个版本只添加一个核心概念，核心框架保持稳定。

---

## 12. 下一步

到目前为止，`AgentLoop.run()` 每次都从空历史开始。如果要让 Agent 连续对话，历史会越来越长，迟早超出模型的上下文上限。

下一章，我们给 Agent 加上**上下文管理**：历史超出预算时，自动把旧消息压缩成摘要。

继续：[第七章：上下文管理 →](./07-context-management.md)
