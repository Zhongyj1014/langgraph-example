from typing import TypedDict, Dict, Any, Optional


class MacroState(TypedDict):
    # --- 输入 ---
    current_date: str  # 分析日期 (如 "2023-10-27")

    # --- 中间产物 (由 Tools 填充) ---
    policy_report: Dict[str, Any]  # Layer 1: 政策报告
    market_report: Dict[str, Any]  # Layer 2: 市场报告
    economy_report: Dict[str, Any]  # Layer 3: 经济报告

    # --- 最终产出 (Layer 2: CIO Output) ---
    final_report: Dict[str, Any]  # Macro Strategist 的最终决策
