import akshare as ak
from .prompts import DISPATCHER_PROMPT, MARKET_SNAPSHOT_TEMPLATE, MACRO_ECONOMY_TEMPLATE
from langchain_core.messages import HumanMessage, SystemMessage
from core.llm import get_llm
from tqdm import tqdm
import re


# 快讯-新闻资讯 7x24小时 资讯数据源
def get_news_info_global():
    """获取快讯-新闻资讯 7x24小时"""

    # 电报-财联社
    stock_info_global_cls_df = ak.stock_info_global_cls(symbol="全部")
    stock_info_global_cls_df_list = stock_info_global_cls_df["内容"].to_list()

    # 全球财经直播-同花顺财经
    stock_info_global_ths_df = ak.stock_info_global_ths()
    stock_info_global_ths_df_list = stock_info_global_ths_df["内容"].to_list()

    # 全球财经直播-富途牛牛
    stock_info_global_futu_df = ak.stock_info_global_futu()
    stock_info_global_futu_df_list = stock_info_global_futu_df["内容"].to_list()

    # 全球财经快讯-新浪财经
    stock_info_global_sina_df = ak.stock_info_global_sina()
    stock_info_global_sina_df_list = stock_info_global_sina_df["内容"].to_list()

    # 全球财经快讯-东方财富
    stock_info_global_em_df = ak.stock_info_global_em()
    stock_info_global_em_df_list = stock_info_global_em_df["摘要"].to_list()

    raw_news = (
        stock_info_global_cls_df_list
        + stock_info_global_ths_df_list
        + stock_info_global_futu_df_list
        + stock_info_global_sina_df_list
        + stock_info_global_em_df_list
    )
    print("新闻资讯数据获取成功！")
    formatted_news = "\n".join([f"{i+1}. {news}" for i, news in enumerate(raw_news)])
    messages = [
        SystemMessage(content=DISPATCHER_PROMPT),
        HumanMessage(content=formatted_news),
    ]
    print("开始分类新闻...")
    response = get_llm().invoke(messages)
    result_text = response.content.strip()

    # --- 本地组装逻辑 ---
    raw_news_dict = {
        "MACRO": [],
        "INDUSTRY": [],
        "STOCK": [],
        "GLOBAL": [],
        "MARKET": [],
        "NOISE": [],
    }
    lines = result_text.split("\n")
    for line in lines:
        match = re.search(r"(\d+)[\.\s]+([A-Z]+)", line)
        if match:
            idx = int(match.group(1)) - 1  # 转为 0-based 索引
            tag = match.group(2)

            if 0 <= idx < len(raw_news) and tag in raw_news_dict:
                raw_news_dict[tag].append(raw_news[idx])
    # 打印结果统计
    # for k, v in raw_news_dict.items():
    #     print(f"{k}: {len(v)} 条")
    #     for news in v:
    #         print(news)
    #         print("-" * 50)
    #     print("\n\n")
    return raw_news_dict


# 市场量价数据工具
class MarketDataTool:

    def all_data(self):
        return {
            "stock_market_activity_legu": self.get_stock_market_activity_legu(),
            "stock_zh_index_spot_sina": self.get_stock_zh_index_spot_sina(),
            "stock_board_industry_name_em": self.get_stock_board_industry_name_em(),
            "stock_sector_fund_flow_rank_em": self.get_stock_sector_fund_flow_rank_em(),
        }

    def get_market_snapshot(self):
        return self._format_market_data(self.all_data())

    # 返回当前赚钱效应分析数据
    def get_stock_market_activity_legu(self):
        stock_market_activity_legu_df = ak.stock_market_activity_legu()
        result_dict = stock_market_activity_legu_df.set_index("item")["value"].to_dict()
        return result_dict

    # 返回当前指数行情数据
    def get_stock_zh_index_spot_sina(self):
        index_spot = ak.stock_zh_index_spot_sina()
        sh_index = index_spot[index_spot["名称"] == "上证指数"].iloc[0]
        sz_index = index_spot[index_spot["名称"] == "深证成指"].iloc[0]
        cyb_index = index_spot[index_spot["名称"] == "创业板指"].iloc[0]

        return {
            "sh_index": sh_index.to_dict(),
            "sz_index": sz_index.to_dict(),
            "cyb_index": cyb_index.to_dict(),
        }

    # 返回当前行业板块和概念板块数据
    def get_stock_board_industry_name_em(self):
        stock_board_industry_name_em_df = ak.stock_board_industry_name_em()
        industry_top_5 = stock_board_industry_name_em_df.head(5)
        industry_bottom_5 = stock_board_industry_name_em_df.tail(5)
        stock_board_concept_name_em_df = ak.stock_board_concept_name_em()
        concept_top_5 = stock_board_concept_name_em_df.head(5)
        concept_bottom_5 = stock_board_concept_name_em_df.tail(5)

        return {
            "industry_top_5": industry_top_5.to_dict(orient="records"),
            "industry_bottom_5": industry_bottom_5.to_dict(orient="records"),
            "concept_top_5": concept_top_5.to_dict(orient="records"),
            "concept_bottom_5": concept_bottom_5.to_dict(orient="records"),
        }

    # 资金净流入排行
    def get_stock_sector_fund_flow_rank_em(self):
        stock_market_fund_flow_df = ak.stock_market_fund_flow()
        market_fund_flow = stock_market_fund_flow_df.tail(1).to_dict(orient="records")[
            0
        ]
        # print(stock_market_fund_flow_df.tail(1).to_dict(orient="records"))

        # TODO: 北向资金当日成交净买额
        # bxjz = ak.stock_hsgt_hist_em(symbol="港股通沪")

        # print(bxjz)
        return market_fund_flow

    def _format_market_data(self, data: dict) -> str:
        """
        将原始市场数据(dict) 转换为 适合LLM阅读的文本报告(str)
        并自动计算 情绪描述(sentiment_desc) 和 资金流向描述(fund_flow_desc)
        """

        # --- 1. 解构数据 ---
        act = data.get("stock_market_activity_legu", {})
        idx = data.get("stock_zh_index_spot_sina", {})
        flow = data.get("stock_sector_fund_flow_rank_em", {})
        top_ind = data.get("stock_board_industry_name_em", {}).get("industry_top_5", [])
        top_con = data.get("stock_board_industry_name_em", {}).get("concept_top_5", [])
        bot_sec = data.get("stock_board_industry_name_em", {}).get(
            "industry_bottom_5", []
        )
        bot_con = data.get("stock_board_industry_name_em", {}).get(
            "concept_bottom_5", []
        )

        # --- 2. 计算 sentiment_desc (情绪描述) ---
        up = float(act.get("上涨", 0))
        down = float(act.get("下跌", 0))
        limit_up = float(act.get("涨停", 0))
        limit_down = float(act.get("跌停", 0))

        sentiment_desc = "情绪平稳"
        if up > 3000 and limit_up > 80:
            sentiment_desc = "🔥 普涨行情 (极好)"
        elif up > down:
            sentiment_desc = "📈 涨多跌少 (较好)"
        elif down > 3500 or limit_down > 30:
            sentiment_desc = "❄️ 普跌行情 (极差)"
        elif down > up * 1.5:  # 比如 下跌3000, 上涨1000
            sentiment_desc = "📉 亏钱效应明显 (差)"
        elif abs(up - down) < 500:
            sentiment_desc = "⚖️ 多空平衡 (震荡)"

        # 特殊判定：赚指数不赚钱 (假设指数涨但个股跌)
        # 这里简单判断：如果下跌家数远多于上涨，但被称为"牛市"通常不合理，Agent会结合指数看
        if down > up * 2:
            sentiment_desc += " (注意: 赚指数不赚钱)"

        # --- 3. 计算 fund_flow_desc (资金博弈描述) ---
        main_net = flow.get("主力净流入-净额", 0) / 1e8
        retail_net = (
            flow.get("中单净流入-净额", 0) + flow.get("小单净流入-净额", 0)
        ) / 1e8

        fund_flow_desc = "资金观望"
        if main_net > 50:
            fund_flow_desc = "🦁 主力大幅抢筹"
        elif main_net > 10:
            fund_flow_desc = "📈 主力小幅流入"
        elif main_net < -50:
            if retail_net > 20:
                fund_flow_desc = "⚠️ 主力大幅出货，散户接盘"
            else:
                fund_flow_desc = "📉 主力大幅流出"
        elif main_net < -10:
            fund_flow_desc = "💸 主力小幅流出"

        # --- 4. 格式化指数数据 ---
        idx_str = []
        for k, v in idx.items():
            if isinstance(v, dict):
                idx_str.append(
                    f"- **{v.get('名称')}**: {v.get('最新价')} ({v.get('涨跌幅')}%) 成交: {v.get('成交额', 0)/1e8:.1f}亿"
                )
        index_text = "\n".join(idx_str)

        # --- 5. 格式化板块数据 ---
        def fmt_list(lst):
            return ", ".join([f"{x['板块名称']}({x['涨跌幅']}%)" for x in lst])

        # --- 6. 填充模板 ---
        return MARKET_SNAPSHOT_TEMPLATE.format(
            # 情绪
            up_count=int(up),
            down_count=int(down),
            flat_count=int(act.get("平盘", 0)),
            limit_up=int(limit_up),
            real_limit_up=int(act.get("真实涨停", 0)),
            st_limit_up=int(act.get("st st*涨停", 0)),
            limit_down=int(limit_down),
            real_limit_down=int(act.get("真实跌停", 0)),
            st_limit_down=int(act.get("st st*跌停", 0)),
            sentiment_desc=sentiment_desc,
            activity=act.get("活跃度", "N/A").replace("%", ""),
            # 指数
            index_data=index_text,
            # 板块
            top_industries=fmt_list(top_ind),
            top_concepts=fmt_list(top_con),
            bottom_sectors=fmt_list(bot_sec),
            bottom_concepts=fmt_list(bot_con),
            # 资金
            main_fund=f"{main_net:.1f}",
            main_fund_pct=flow.get("主力净流入-净占比", 0),
            super_large_fund=f"{flow.get('超大单净流入-净额', 0)/1e8:.1f}",
            super_large_pct=flow.get("超大单净流入-净占比", 0),
            large_fund=f"{flow.get('大单净流入-净额', 0)/1e8:.1f}",
            large_pct=flow.get("大单净流入-净占比", 0),
            medium_fund=f"{flow.get('中单净流入-净额', 0)/1e8:.1f}",
            medium_pct=flow.get("中单净流入-净占比", 0),
            small_fund=f"{flow.get('小单净流入-净额', 0)/1e8:.1f}",
            small_pct=flow.get("小单净流入-净占比", 0),
            fund_flow_desc=fund_flow_desc,
        )


class MarketEnvironmentTool:
    """
    宏观经济指标工具
    1. 增长类指标 (Growth) —— 判断经济是冷是热
    PMI (采购经理人指数)、GDP (国内生产总值)、工业增加值

    2. 通胀类指标 (Inflation) —— 判断通胀是高是低
    CPI (居民消费价格指数)、PPI (生产者物价指数)

    3. 流动性类指标 (Liquidity) —— 判断流动性是松是紧
    货币供应量、M1/M2 剪刀差、社融增量、利率水平
    """

    def all_data(self):
        return {
            "get_growth_target_data": self.get_growth_target_data(),
            "get_inflation_target_data": self.get_inflation_target_data(),
            "get_liquidity_target_data": self.get_liquidity_target_data(),
        }

    def get_environment_snapshot(self):
        """获取宏观经济数据并填充到模板中"""
        # 1. 获取各类数据
        growth = self.get_growth_target_data()
        inflation = self.get_inflation_target_data()
        liquidity = self.get_liquidity_target_data()

        # 2. 解包具体数据
        pmi = growth.get("pmi_data", {})
        gdp = growth.get("gdp_data", {})
        ind = growth.get("gyzjz_data", {})

        cpi = inflation.get("cpi_data", {})
        ppi = inflation.get("ppi_data", {})

        money = liquidity.get("money_supply_data", {})
        rates = liquidity.get("bond_zh_us_rate_data", {})

        # 3. 数据清洗与预处理 (改进版: 返回 None 而不是 0.0)
        def get_val(data, key):
            val = data.get(key)
            # 处理 None 或 nan
            if val is None or (isinstance(val, float) and val != val):
                return None
            return val

        # 4. 辅助格式化函数
        def fmt(val, suffix="%"):
            return f"{val:.2f}{suffix}" if val is not None else "N/A (数据缺失)"

        # 5. 获取原始值
        ppi_val = get_val(ppi, "当月同比增长")
        cpi_val = get_val(cpi, "全国-同比增长")
        m1_val = get_val(money, "货币(M1)-同比增长")
        m2_val = get_val(money, "货币和准货币(M2)-同比增长")
        cn_10y = get_val(rates, "中国国债收益率10年")
        us_10y = get_val(rates, "美国国债收益率10年")
        pmi_man = get_val(pmi, "制造业-指数")
        pmi_non_man = get_val(pmi, "非制造业-指数")
        gdp_val = get_val(gdp, "国内生产总值-同比增长")
        ind_val = get_val(ind, "同比增长")

        # 6. 计算衍生指标 (带 None 检查)
        ppi_cpi_gap = (
            ppi_val - cpi_val if (ppi_val is not None and cpi_val is not None) else None
        )
        m1_m2_gap = (
            m1_val - m2_val if (m1_val is not None and m2_val is not None) else None
        )
        rate_gap = (
            cn_10y - us_10y if (cn_10y is not None and us_10y is not None) else None
        )

        # 7. 生成描述性文字
        pmi_man_desc = "N/A"
        if pmi_man is not None:
            pmi_man_desc = "扩张" if pmi_man > 50 else "收缩"

        ppi_desc = ""
        if ppi_val is not None:
            ppi_desc = "通胀" if ppi_val > 0 else "通缩"

        profit_desc = "N/A"
        if ppi_cpi_gap is not None:
            profit_desc = "上游受益" if ppi_cpi_gap > 0 else "下游受益"

        liquidity_desc = "N/A"
        if m1_m2_gap is not None:
            liquidity_desc = "资金活化" if m1_m2_gap > 0 else "资金空转"

        rate_desc = "N/A"
        if rate_gap is not None:
            rate_desc = "利差倒挂" if rate_gap < 0 else "利差正常"

        # 8. 填充模板
        return MACRO_ECONOMY_TEMPLATE.format(
            gdp_growth=fmt(gdp_val),
            gdp_quarter=gdp.get("季度", "N/A"),
            industry_growth=fmt(ind_val),
            pmi_man=fmt(pmi_man, ""),
            pmi_man_desc=pmi_man_desc,
            pmi_non_man=fmt(pmi_non_man, ""),
            cpi=fmt(cpi_val),
            ppi=fmt(ppi_val),
            ppi_desc=ppi_desc,
            ppi_cpi_gap=fmt(ppi_cpi_gap),
            profit_desc=profit_desc,
            m2_growth=fmt(m2_val),
            m1_growth=fmt(m1_val),
            m1_m2_gap=fmt(m1_m2_gap),
            liquidity_desc=liquidity_desc,
            cn_10y=fmt(cn_10y),
            us_10y=fmt(us_10y),
            rate_gap=fmt(rate_gap),
            rate_desc=rate_desc,
        )

    def get_growth_target_data(self):
        try:
            macro_china_pmi_df = ak.macro_china_pmi()
            pmi_data = macro_china_pmi_df.head(1).to_dict(orient="records")[0]
        except Exception as e:
            print("获取PMI数据失败")
            pmi_data = {}

        try:
            macro_china_gdp_df = ak.macro_china_gdp()
            gdp_data = macro_china_gdp_df.head(1).to_dict(orient="records")[0]
        except Exception as e:
            print("获取GDP数据失败")
            gdp_data = {}

        try:
            macro_china_gyzjz_df = ak.macro_china_gyzjz()
            gyzjz_data = macro_china_gyzjz_df.tail(1).to_dict(orient="records")[0]
        except Exception as e:
            print("获取工业增加值数据失败")
            gyzjz_data = {}

        return {
            "pmi_data": pmi_data,
            "gdp_data": gdp_data,
            "gyzjz_data": gyzjz_data,
        }

    def get_inflation_target_data(self):
        try:
            macro_china_cpi_df = ak.macro_china_cpi()
            cpi_data = macro_china_cpi_df.head(1).to_dict(orient="records")[0]
        except Exception as e:
            print("获取CPI数据失败")
            cpi_data = {}

        try:
            macro_china_ppi_df = ak.macro_china_ppi()
            ppi_data = macro_china_ppi_df.head(1).to_dict(orient="records")[0]
        except Exception as e:
            print("获取PPI数据失败")
            ppi_data = {}

        return {
            "cpi_data": cpi_data,
            "ppi_data": ppi_data,
        }

    def get_liquidity_target_data(self):
        try:
            macro_china_money_supply_df = ak.macro_china_money_supply()
            money_supply_data = macro_china_money_supply_df.head(1).to_dict(
                orient="records"
            )[0]
        except Exception as e:
            print("获取货币供应量数据失败")
            money_supply_data = {}

        try:
            bond_zh_us_rate_df = ak.bond_zh_us_rate(start_date=20251201)
            bond_zh_us_rate_data = bond_zh_us_rate_df.tail(1).to_dict(orient="records")[
                0
            ]
        except Exception as e:
            print("获取美国10年期国债数据失败")
            bond_zh_us_rate_data = {}

        return {
            "money_supply_data": money_supply_data,
            "bond_zh_us_rate_data": bond_zh_us_rate_data,
        }


if __name__ == "__main__":
    # print(MarketDataTool().get_stock_market_activity_legu())
    # print(MarketDataTool().all_data())

    print(MarketEnvironmentTool().get_environment_snapshot())
    # print(MarketEnvironmentTool().get_inflation_target_data())
    # print(MarketEnvironmentTool().get_growth_target_data())
