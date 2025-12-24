import akshare as ak


class IndustryDataTool:
    def get_industry_data(self, top_n=10):
        # --- 1. 获取原始数据 ---
        # 行业涨幅
        ind_board = ak.stock_board_industry_name_em()
        # 行业资金
        ind_fund = ak.stock_sector_fund_flow_rank(
            indicator="今日", sector_type="行业资金流"
        )
        # 概念涨幅
        con_board = ak.stock_board_concept_name_em()
        # 概念资金
        con_fund = ak.stock_sector_fund_flow_rank(
            indicator="今日", sector_type="概念资金流"
        )

        # --- 2. 辅助函数: 数据清洗 ---
        def clean_board(df, name_col="板块名称", sort_col="涨跌幅"):
            """清洗行情榜单: 按涨幅降序, 取Top N"""
            # 确保是数值类型
            df[sort_col] = df[sort_col].astype(float)
            sorted_df = df.sort_values(by=sort_col, ascending=False).head(top_n)

            res = []
            for _, row in sorted_df.iterrows():
                res.append(
                    {
                        "名称": row[name_col],
                        "涨跌幅": f"{row[sort_col]}%",
                        "换手率": f"{row['换手率']}%",
                        "领涨股": row["领涨股票"],
                        "领涨股涨幅": f"{row['领涨股票-涨跌幅']}%",
                    }
                )
            return res

        def clean_fund(df, name_col="名称", flow_col="今日主力净流入-净额"):
            """清洗资金榜单: 按净流入降序, 取Top N"""
            # 确保数值类型 (akshare返回的通常是float，但有时会有单位问题，这里假设是纯数字或已转好)
            # 注意: akshare 的净流入单位通常是 '元'

            # 排序
            sorted_df = df.sort_values(by=flow_col, ascending=False).head(top_n)

            res = []
            for _, row in sorted_df.iterrows():
                # 转为亿元
                flow_val = row[flow_col]
                flow_str = f"{flow_val / 100000000:.2f}亿"

                res.append(
                    {
                        "名称": row[name_col],
                        "主力净流入": flow_str,
                        "净流入占比": f"{row['今日主力净流入-净占比']}%",
                        "主力最大买入": row["今日主力净流入最大股"],
                    }
                )
            return res

        # --- 3. 执行清洗 ---
        snapshot = {
            "industry_gainers": clean_board(ind_board, "板块名称", "涨跌幅"),
            "industry_flows": clean_fund(ind_fund, "名称", "今日主力净流入-净额"),
            "concept_gainers": clean_board(con_board, "板块名称", "涨跌幅"),
            "concept_flows": clean_fund(con_fund, "名称", "今日主力净流入-净额"),
        }
        return snapshot


if __name__ == "__main__":
    print(IndustryDataTool().get_industry_data())
