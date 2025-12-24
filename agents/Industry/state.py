from typing import TypedDict, List, Dict, Any


class IndustryState(TypedDict):
    """
    Industry Agent 的状态管理
    """

    # --- 输入 (来自上游 Macro Agent) ---
    current_date: str
    industry_news: List[str]  # 行业相关新闻列表 (从 Macro news_data["INDUSTRY"] 获取)

    # --- 中间产物 (Internal) ---
    quant_data_str: str  # Step 1: 量化初筛的 CSV 字符串
    validated_sectors: List[Dict[str, Any]]  # Step 2: 逻辑校验后的板块列表

    # --- 输出 (下游 Fundamental Agent 使用) ---
    selected_industries: List[Dict[str, Any]]  # Step 3: 最终选定的赛道
    industry_report: str  # 最终分析报告
