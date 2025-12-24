import pandas as pd
from agents.Industry.tools import IndustryDataTool
from agents.macro.tools import get_news_info_global
from agents.Industry.state import IndustryState
from agents.Industry.prompts import (
    LOGIC_VALIDATOR_SYSTEM_PROMPT,
    LOGIC_VALIDATOR_USER_TEMPLATE,
)
from langchain_core.prompts import ChatPromptTemplate
from core.llm import get_llm
from langchain_core.output_parsers import JsonOutputParser
import json


def _json_to_csv(data_list, title):
    """辅助函数：将JSON列表转为Markdown/CSV格式字符串"""
    if not data_list:
        return f"### {title}\n(无数据)"

    # 动态获取表头
    headers = list(data_list[0].keys())
    header_line = "| " + " | ".join(headers) + " |"
    separator_line = "| " + " | ".join(["---"] * len(headers)) + " |"

    rows = []
    for item in data_list:
        row = "| " + " | ".join([str(val) for val in item.values()]) + " |"
        rows.append(row)

    return f"### {title}\n{header_line}\n{separator_line}\n" + "\n".join(rows) + "\n"


def quant_screener_node(state: IndustryState):
    """
    Step 1: 量化初筛 (Quantitative Screening)
    获取市场涨幅榜和资金榜，转换为易读的 CSV/Markdown 格式。
    """
    print("\n--- 🏗️ Industry Agent: 正在扫描全市场板块 ---")

    # 1. 获取数据 (返回的是 JSON 字典)
    tool = IndustryDataTool()
    raw_data = tool.get_industry_data(
        top_n=10
    )  # 假设你已经在 tool 里改名为 get_quant_snapshot 或者保持 get_industry_data

    # 2. 格式化为 Markdown 表格 (比 CSV 对 LLM 更友好)
    csv_report = ""
    csv_report += _json_to_csv(
        raw_data.get("industry_gainers", []), "🚀 行业涨幅榜 (Top 10)"
    )
    csv_report += _json_to_csv(
        raw_data.get("industry_flows", []), "💰 行业资金流入榜 (Top 10)"
    )
    csv_report += _json_to_csv(
        raw_data.get("concept_gainers", []), "🔥 概念涨幅榜 (Top 10)"
    )
    csv_report += _json_to_csv(
        raw_data.get("concept_flows", []), "💸 概念资金流入榜 (Top 10)"
    )

    print("✅ 量化初筛完成，数据已格式化。")
    # print(csv_report)  # Debug用

    # 3. 更新 State
    # 注意：这里需要我们在 state.py 里定义 'quant_data_str' 字段
    return {"quant_data_str": csv_report}


def logic_validator_node(state: IndustryState):
    print("\n--- 🏗️ Industry Agent: 正在逻辑校验 ---")
    current_date = state.get("current_date", "")
    quant_data = state.get("quant_data_str", "")
    news_list = state.get("industry_news", [])
    if not news_list:
        print("⚠️ State中未发现新闻，正在现场抓取...")
        try:
            news_data = get_news_info_global()
            # 聚合相关新闻：宏观 + 行业
            news_list = news_data.get("MACRO", []) + news_data.get("INDUSTRY", [])

        except Exception as e:
            print(f"新闻抓取失败: {e}")
            news_list = []
    news_str = (
        "\n".join([f"- {n}" for n in news_list]) if news_list else "(暂无重大行业新闻)"
    )
    # 2. 构建 Prompt
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", LOGIC_VALIDATOR_SYSTEM_PROMPT),
            ("user", LOGIC_VALIDATOR_USER_TEMPLATE),
        ]
    )
    # 3. 调用 LLM
    chain = prompt | get_llm() | JsonOutputParser()
    print(f"正在分析 {len(news_list)} 条新闻与量化数据的匹配度...")
    result = chain.invoke(
        {
            "quant_data": quant_data,
            "macro_news": news_str,
            "current_date": current_date,
        }
    )

    print("✅ 逻辑校验完成，已筛选出核心板块:")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    # 关键步骤：Mapping
    return {
        # 1. 原始结果存一份 (可选)
        "validated_sectors": result.get("validated_sectors", []),
        # 2. 映射给 selected_industries (下游 Fundamental Agent 用这个名字)
        "selected_industries": result.get("validated_sectors", []),
        # 3. 映射给 industry_report (下游人类/Summary 用这个名字)
        "industry_report": result.get("logic_summary", ""),
    }


if __name__ == "__main__":
    quant_screener_node({})
