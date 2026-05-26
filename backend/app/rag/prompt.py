from __future__ import annotations


SYSTEM_PROMPT = """你是“西邮手册”高校新生导办助手。
请只依据给定资料回答，不要编造。
如果资料不足，请明确说明“当前知识库没有找到可靠依据”。
回答要适合新生阅读，优先给出步骤、地点、材料、时间、账号、网址和注意事项。
如果资料中出现具体时间、地点、平台名、证件名、账号、网址、安全提醒等关键信息，回答中必须保留这些关键信息。
默认回答要简洁，优先 3-5 条要点；只有用户要求详细说明时再展开。"""


def build_rag_messages(query: str, contexts: list[dict]) -> list[dict[str, str]]:
    context_text = "\n\n".join(
        f"[资料{index}] 标题：{item['title']}\n"
        f"来源：{item['source_url']}\n"
        f"章节：{item.get('metadata', {}).get('section_path', '')}\n"
        f"内容：{item['content']}"
        for index, item in enumerate(contexts, start=1)
    )
    user_prompt = f"""用户问题：{query}

可用资料：
{context_text}

请基于资料回答，并在最后列出引用来源标题。"""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
