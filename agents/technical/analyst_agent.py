from langchain_core.messages import SystemMessage, HumanMessage
from agents.technical.prompts import (
    TECHNICAL_ANALYSIS_SYSTEM_PROMPT,
)
from core.llm import get_llm


def analyst_agent(
    symbol: str, raw_context: str, evolutionary_rules: str, industry: str
):
    analyst_prompt = TECHNICAL_ANALYSIS_SYSTEM_PROMPT.format(
        symbol=symbol, evolutionary_rules=evolutionary_rules, industry=industry
    )
    # 构造消息：System (身份+规则) + Human (数据)
    messages = [
        SystemMessage(content=analyst_prompt),
        HumanMessage(
            content=f"这是我收集到的所有市场数据，请基于此撰写深度分析报告：\n\n{raw_context}"
        ),
    ]
    # 3. 调用 LLM (纯文本生成，不带工具)
    print("📝 LLM is thinking...")
    response = get_llm().invoke(messages)
    final_report = response.content
    return final_report


if __name__ == "__main__":
    print(analyst_agent("000001", "这是一个测试数据", "这是一个测试规则"))
