import akshare as ak
from langchain_core.tools import tool
from datetime import datetime, timedelta
import pandas as pd
import textwrap
import numpy as np


end_date = datetime.now().strftime("%Y%m%d")


def get_market_code(stock_code: str) -> str:
    """
    根据股票代码判断所属交易所

    Args:
        stock_code: 股票代码（6位数字）

    Returns:
        'sh' - 上海证券交易所
        'sz' - 深圳证券交易所
        'bj' - 北京证券交易所
    """
    if not stock_code or len(stock_code) < 6:
        raise ValueError(f"无效的股票代码: {stock_code}")

    # 获取前缀
    prefix = stock_code[:3]
    first_digit = stock_code[0]

    # 上海证券交易所
    if prefix in ["600", "601", "603", "605", "688", "689", "900"]:
        return "sh"

    # 深圳证券交易所
    elif prefix in ["000", "001", "002", "200", "300", "301"]:
        return "sz"

    # 北京证券交易所
    elif first_digit in ["4", "8"]:
        return "bj"

    else:
        # 默认返回深圳（可根据需要调整）
        return "sz"


def get_calculate_sar(high, low, close, af_step=0.02, af_max=0.2):
    """
    计算SAR抛物线指标

    参数：
    high: 最高价序列
    low: 最低价序列
    close: 收盘价序列
    af_step: 加速因子步长，默认0.02
    af_max: 加速因子最大值，默认0.2

    返回：
    sar: SAR值序列
    trend: 趋势序列（1表示上涨，-1表示下跌）
    """
    length = len(high)

    # 初始化数组
    sar = np.zeros(length)
    trend = np.zeros(length)  # 1表示上涨，-1表示下跌
    ep = np.zeros(length)  # 极值点
    af = np.zeros(length)  # 加速因子

    # 初始化第一个趋势（使用前两天判断）
    if close[1] > close[0]:
        trend[1] = 1
        ep[1] = high[1]  # 上涨取高点
        sar[1] = low[0]  # 上涨SAR取前一日低点
    else:
        trend[1] = -1
        ep[1] = low[1]  # 下跌取低点
        sar[1] = high[0]  # 下跌SAR取前一日高点

    af[1] = af_step

    # 逐日计算SAR
    for i in range(2, length):
        # 1. 计算SAR初值
        sar[i] = sar[i - 1] + af[i - 1] * (ep[i - 1] - sar[i - 1])

        # 2. 判断趋势是否改变
        if trend[i - 1] == 1:  # 前一日为上涨趋势
            # 如果当日最低价低于SAR，趋势转为下跌
            if low[i] < sar[i]:
                trend[i] = -1
                sar[i] = max(high[i], high[i - 1])  # 转向时取最近两天的最高价
                ep[i] = low[i]
                af[i] = af_step
            else:
                trend[i] = 1
                # 上涨趋势中，SAR不能高于前两日的最低价
                sar[i] = (
                    min(sar[i], low[i - 1], low[i - 2])
                    if i > 2
                    else min(sar[i], low[i - 1])
                )
                # 创新高时，加速因子增加
                if high[i] > ep[i - 1]:
                    ep[i] = high[i]
                    af[i] = min(af[i - 1] + af_step, af_max)
                else:
                    ep[i] = ep[i - 1]
                    af[i] = af[i - 1]

        else:  # 前一日为下跌趋势
            # 如果当日最高价高于SAR，趋势转为上涨
            if high[i] > sar[i]:
                trend[i] = 1
                sar[i] = min(low[i], low[i - 1])  # 转向时取最近两天的最低价
                ep[i] = high[i]
                af[i] = af_step
            else:
                trend[i] = -1
                # 下跌趋势中，SAR不能低于前两日的最高价
                sar[i] = (
                    max(sar[i], high[i - 1], high[i - 2])
                    if i > 2
                    else max(sar[i], high[i - 1])
                )
                # 创新低时，加速因子增加
                if low[i] < ep[i - 1]:
                    ep[i] = low[i]
                    af[i] = min(af[i - 1] + af_step, af_max)
                else:
                    ep[i] = ep[i - 1]
                    af[i] = af[i - 1]

    return pd.Series(sar), pd.Series(trend)


def get_calculate_rsi(prices, period=6):
    """
    计算RSI指标（按照东方财富的计算方法）

    参数:
    prices: 收盘价序列
    period: RSI计算周期，通常为6、12、24
    """
    # 计算价格变化
    delta = prices.diff()

    # 分别获取上涨和下跌数值
    up = delta.copy()
    up[up < 0] = 0
    down = -delta.copy()
    down[down < 0] = 0

    # 计算EMA
    up_ema = up.ewm(com=period - 1, adjust=False).mean()
    down_ema = down.ewm(com=period - 1, adjust=False).mean()

    # 计算RS和RSI
    rs = up_ema / down_ema
    rsi = 100 - (100 / (1 + rs))

    return rsi


def get_calculate_dmi(hist, n=14, m=6):
    """
    计算DMI指标（严格按照东方财富的计算方法）

    参数：
    hist: DataFrame，包含最高价(最高)、最低价(最低)、收盘价(收盘)数据
    n: DMI计算周期，默认14
    m: ADXR平均天数，默认6
    """
    df = hist.copy()

    # 1. 计算真实波幅TR
    tr = pd.DataFrame()
    tr["HL"] = abs(df["最高"] - df["最低"])
    tr["HY"] = abs(df["最高"] - df["收盘"].shift(1))
    tr["LY"] = abs(df["最低"] - df["收盘"].shift(1))
    df["TR"] = tr.max(axis=1)

    # 2. 计算方向动量DM
    df["HD"] = df["最高"] - df["最高"].shift(1)
    df["LD"] = df["最低"].shift(1) - df["最低"]

    # 3. 计算+DM和-DM
    df["+DM"] = 0.0
    df["-DM"] = 0.0

    condition_plus = (df["HD"] > 0) & (df["HD"] > df["LD"])
    condition_minus = (df["LD"] > 0) & (df["LD"] > df["HD"])

    df.loc[condition_plus, "+DM"] = df.loc[condition_plus, "HD"]
    df.loc[condition_minus, "-DM"] = df.loc[condition_minus, "LD"]

    # 4. 计算平滑值（使用EMA）
    df["TR14"] = df["TR"].ewm(span=n, adjust=False).mean()
    df["+DM14"] = df["+DM"].ewm(span=n, adjust=False).mean()
    df["-DM14"] = df["-DM"].ewm(span=n, adjust=False).mean()

    # 5. 计算PDI和MDI
    df["PDI"] = (df["+DM14"] / df["TR14"]) * 100
    df["MDI"] = (df["-DM14"] / df["TR14"]) * 100

    # 6. 计算DX
    df["DX"] = abs(df["PDI"] - df["MDI"]) / (df["PDI"] + df["MDI"]) * 100

    # 7. 计算ADX（使用EMA）
    df["ADX"] = df["DX"].ewm(span=m, adjust=False).mean()

    # 8. 计算ADXR
    df["ADXR"] = (df["ADX"] + df["ADX"].shift(m)) / 2

    # 清理中间计算列
    columns_to_keep = ["PDI", "MDI", "ADX", "ADXR"]
    result = df[columns_to_keep].copy()

    return result


def get_calculate_obv(hist):
    """
    计算OBV指标（按照东方财富的计算方法）

    OBV = 前一日OBV + 今日成交量 （若收盘价＞前收）
    OBV = 前一日OBV - 今日成交量 （若收盘价＜前收）
    OBV = 前一日OBV （若收盘价＝前收）
    """
    df = hist.copy()

    # 计算价格变动
    price_change = df["收盘"] - df["收盘"].shift(1)

    # 初始化OBV序列
    df["OBV"] = 0.0

    # 第一个值设为当天成交量
    df.loc[df.index[0], "OBV"] = df["成交量"].iloc[0]

    # 计算OBV
    for i in range(1, len(df)):
        if price_change.iloc[i] > 0:  # 上涨
            df.loc[df.index[i], "OBV"] = df["OBV"].iloc[i - 1] + df["成交量"].iloc[i]
        elif price_change.iloc[i] < 0:  # 下跌
            df.loc[df.index[i], "OBV"] = df["OBV"].iloc[i - 1] - df["成交量"].iloc[i]
        else:  # 平盘
            df.loc[df.index[i], "OBV"] = df["OBV"].iloc[i - 1]

    # 计算MAOBV，使用EMA而不是简单移动平均
    df["MAOBV"] = df["OBV"].ewm(span=5, adjust=False).mean()

    return df[["OBV", "MAOBV"]]


@tool
def get_realtime_data(symbol: str) -> str:
    """返回指定 symbol 当天的实时行情数据 （前复权价格）
    Args:
        symbol: 股票代码，格式必须为6位数字，例如 '000895' (深市) 或 '600519' (沪市)。
                不要传入股票名称。
    Returns:
        str: 股票当天实时行情数据（前复权价格），以 CSV 格式返回。如果获取失败，返回错误信息。

    """
    try:
        stock_individual_spot_xq_df = ak.stock_individual_spot_xq(
            symbol=f"{get_market_code(symbol).upper()}{symbol}",
            token="7ed879d430984f6ea5a546808b7b9fcd64f39eb9",
        )
        csv_string = stock_individual_spot_xq_df.to_csv(index=False, header=False)

        return f"""
        --- 股票代码: {symbol} 最新实时行情（前复权价格） ---
            {csv_string}
        """
    except Exception as e:
        print(f"⚠️  股票代码: {symbol} 实时行情获取失败: {e}")
        return f"股票代码: {symbol} 实时行情获取失败。"


@tool
def get_historical_data(symbol: str) -> str:
    """获取股票 symbol 过去3年的核心统计数据。
    Args:
        symbol: 股票代码，格式必须为6位数字，例如 '000895' (深市) 或 '600519' (沪市)。
                不要传入股票名称。
    Returns:
        str: 股票近三年的历史核心数据。
        返回字段说明：
        - 52周最高/最低（元）: 判断当前价格所处的相对位置（高位/低位）。
        - 52周均价（元）: 长期持仓的平均成本线。
        - 年度涨跌幅（%）: 判断股票的年度涨跌幅。
        - 价格波动率（%）: 衡量股票的风险程度，数值越大风险越大。
    """

    start_date = (datetime.now() - timedelta(days=365 * 3)).strftime("%Y%m%d")
    try:
        hist = ak.stock_zh_a_hist(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            adjust="qfq",
        )

        price_stats = pd.DataFrame(
            [
                {
                    "当前价格(元)": hist["收盘"].iloc[-1],
                    "52周最高(元)": hist["收盘"].max(),
                    "52周最低(元)": hist["收盘"].min(),
                    "52周均价(元)": hist["收盘"].mean(),
                    "年度涨跌幅(%)": (
                        (hist["收盘"].iloc[-1] / hist["收盘"].iloc[0] - 1) * 100
                    ),
                    "价格波动率(%)": hist["收盘"].std(),
                }
            ]
        ).T.to_csv(header=False)

        return f"""
            --- 股票代码: {symbol} 过去3年的核心统计数据 ---
            {price_stats}
        """
    except Exception as e:
        print(f"⚠️  股票代码: {symbol} 历史数据获取失败: {e}")
        return f"股票代码: {symbol} 历史数据获取失败。"


@tool
def get_valuation_summary(symbol: str) -> str:
    """
    获取股票的核心估值指标及其历史分位数。
    Args:
        symbol: 股票代码 (如 '600519')。
    Returns:
        str: 包含 PE/PB/PEG/PCF/PSR 的当前值、历史分位数(%)、历史均值等统计数据的文本。
    Use this tool when: 需要快速判断股票当前是"便宜"还是"贵"（高估/低估）。
    """
    try:
        stock_value_em_df = ak.stock_value_em(symbol=symbol)
        pe_data = stock_value_em_df["PE(TTM)"]
        pb_data = stock_value_em_df["市净率"]
        peg_data = stock_value_em_df["PEG值"]
        pcf_data = stock_value_em_df["市现率"]
        psr_data = stock_value_em_df["市销率"]

        current_pe = pe_data.iloc[-1]
        current_pb = pb_data.iloc[-1]
        current_peg = peg_data.iloc[-1]
        current_pcf = pcf_data.iloc[-1]
        current_psr = psr_data.iloc[-1]

        # PE统计
        pe_median = pe_data.median()  # 中位数
        pe_mean = pe_data.mean()  # 平均值
        pe_min = pe_data.min()  # 最小值
        pe_max = pe_data.max()  # 最大值
        pe_std = pe_data.std()  # 标准差
        pe_percentile = (
            (pe_data < current_pe).sum() / len(pe_data) * 100
        )  # 分位数 = 有多少比例的历史值小于当前值
        pe_df = pd.DataFrame(
            [
                {
                    "当前PE(TTM)": float(current_pe),
                    "PE历史分位数(%)": float(pe_percentile),
                    "PE中位数": float(pe_median),
                    "PE均值": float(pe_mean),
                    "PE最小值": float(pe_min),
                    "PE最大值": float(pe_max),
                    "PE标准差": float(pe_std),
                }
            ]
        )

        # PB统计
        pb_median = pb_data.median()
        pb_mean = pb_data.mean()
        pb_min = pb_data.min()
        pb_max = pb_data.max()
        pb_std = pb_data.std()
        pb_percentile = (
            (pb_data < current_pb).sum() / len(pb_data) * 100
        )  # 计算PB历史分位数
        pb_df = pd.DataFrame(
            [
                {
                    "当前PB": float(current_pb),
                    "PB历史分位数(%)": float(pb_percentile),
                    "PB中位数": float(pb_median),
                    "PB均值": float(pb_mean),
                    "PB最小值": float(pb_min),
                    "PB最大值": float(pb_max),
                    "PB标准差": float(pb_std),
                }
            ]
        )

        # PEG统计
        peg_median = peg_data.median()
        peg_mean = peg_data.mean()
        peg_min = peg_data.min()
        peg_max = peg_data.max()
        peg_std = peg_data.std()
        peg_percentile = (
            (peg_data < current_peg).sum() / len(peg_data) * 100
        )  # 计算PEG历史分位数
        peg_df = pd.DataFrame(
            [
                {
                    "当前PEG": float(current_peg),
                    "PEG历史分位数(%)": float(peg_percentile),
                    "PEG中位数": float(peg_median),
                    "PEG均值": float(peg_mean),
                    "PEG最小值": float(peg_min),
                    "PEG最大值": float(peg_max),
                    "PEG标准差": float(peg_std),
                }
            ]
        )

        # PCF统计
        pcf_median = pcf_data.median()
        pcf_mean = pcf_data.mean()
        pcf_min = pcf_data.min()
        pcf_max = pcf_data.max()
        pcf_std = pcf_data.std()
        pcf_percentile = (
            (pcf_data < current_pcf).sum() / len(pcf_data) * 100
        )  # 计算PCF历史分位数
        pcf_df = pd.DataFrame(
            [
                {
                    "当前PCF": float(current_pcf),
                    "PCF历史分位数(%)": float(pcf_percentile),
                    "PCF中位数": float(pcf_median),
                    "PCF均值": float(pcf_mean),
                    "PCF最小值": float(pcf_min),
                    "PCF最大值": float(pcf_max),
                    "PCF标准差": float(pcf_std),
                }
            ]
        )

        # PSR统计
        psr_median = psr_data.median()
        psr_mean = psr_data.mean()
        psr_min = psr_data.min()
        psr_max = psr_data.max()
        psr_std = psr_data.std()
        psr_percentile = (
            (psr_data < current_psr).sum() / len(psr_data) * 100
        )  # 计算PSR历史分位数
        psr_df = pd.DataFrame(
            [
                {
                    "当前PSR": float(current_psr),
                    "PSR历史分位数(%)": float(psr_percentile),
                    "PSR中位数": float(psr_median),
                    "PSR均值": float(psr_mean),
                    "PSR最小值": float(psr_min),
                    "PSR最大值": float(psr_max),
                    "PSR标准差": float(psr_std),
                }
            ]
        )

        output = f"""
        --- 股票代码: {symbol} 核心估值指标及其历史分位数 ---
        ## 1. 市盈率(PE)数据
        {pe_df.to_csv(index=False)}

        ## 2. 市净率(PB)数据
        {pb_df.to_csv(index=False)}

        ## 3. 市盈率(PEG)数据
        {peg_df.to_csv(index=False)}

        ## 4. 市现率(PCF)数据
        {pcf_df.to_csv(index=False)}

        ## 5. 市销率(PSR)数据
        {psr_df.to_csv(index=False)}

        **数据说明**
        - 基于{len(pe_data)}个交易日的历史数据
        - 数据时间跨度：约{len(pe_data)/250:.1f}年
        """
        return output
    except Exception as e:
        print(f"⚠️  股票代码: {symbol} 估值数据获取失败: {e}")
        return f"股票代码: {symbol} 估值数据获取失败。"


@tool
def get_financial_comparison(symbol: str) -> str:
    """
    获取股票的深度财务对比数据（同行业比较）。

    Args:
        symbol: 股票代码。

    Returns:
        str: 包含成长性、盈利能力(杜邦分析)、公司规模等维度的同行业对比数据。
    Use this tool when: 需要进行深度基本面分析，或对比该股票与同行业竞争对手的优劣时。
    不要用于: 仅仅查询当前股价或简单估值。
    """
    market_code = get_market_code(symbol)
    new_symbol = f"{market_code.upper()}{symbol}"
    try:
        # 成长性比较
        stock_zh_growth_comparison_em_df = (
            ak.stock_zh_growth_comparison_em(symbol=new_symbol)
            .fillna("--")
            .to_csv(index=False)
        )
        # 估值比较
        stock_zh_valuation_comparison_em_df = (
            ak.stock_zh_valuation_comparison_em(symbol=new_symbol)
            .fillna("--")
            .to_csv(index=False)
        )

        # 杜邦分析比较
        stock_zh_dupont_comparison_em_df = (
            ak.stock_zh_dupont_comparison_em(symbol=new_symbol)
            .fillna("--")
            .to_csv(index=False)
        )

        # 公司规模比较
        stock_zh_scale_comparison_em_df = (
            ak.stock_zh_scale_comparison_em(symbol=new_symbol)
            .fillna("--")
            .T.to_csv(header=False)
        )
        output = f"""
        --- 股票代码: {symbol} 同行业财务对比数据 --- 
        ## 1. 成长性比较分析数据
        {stock_zh_growth_comparison_em_df}

        ## 2. 估值比较分析数据
        {stock_zh_valuation_comparison_em_df}

        ## 3. 杜邦分析比较分析数据
        {stock_zh_dupont_comparison_em_df}

        ## 4. 公司规模比较分析数据
        {stock_zh_scale_comparison_em_df}
        """
        return output
    except Exception as e:
        print(f"⚠️  获取股票的深度财务对比数据（同行业比较）: {e}")
        return f"股票代码: {symbol} 财务对比数据获取失败。"


@tool
def get_fund_flow_data(symbol: str) -> str:
    """
    获取全方位的资金流向数据，包括个股、大盘和行业板块。

    Args:
        symbol: 股票代码 (如 601899)。

    Returns:
        str: 包含以下三类数据的 CSV 文本：
        1. 个股近10日资金流向 (主力净流入、超大单/大单/中单/小单分布)。
        2. 大盘整体资金流向 (判断市场热度)。
        3. 行业板块资金流向排行 (今日/5日/10日)，用于判断该股票所属板块是否处于风口。

    Use this tool when: 需要分析主力资金动向、判断板块轮动或验证"量价配合"关系时。
    """
    try:
        today_df = ak.stock_sector_fund_flow_rank(
            indicator="今日", sector_type="行业资金流"
        )
        five_day_df = ak.stock_sector_fund_flow_rank(
            indicator="5日", sector_type="行业资金流"
        )
        ten_day_df = ak.stock_sector_fund_flow_rank(
            indicator="10日", sector_type="行业资金流"
        )

        market_code = get_market_code(symbol)

        # 个股资金流向历史数据
        stock_individual_fund_flow = (
            ak.stock_individual_fund_flow(stock=symbol, market=market_code)
            .sort_values(by="日期", ascending=False)
            .head(10)
            .to_csv(index=False)
        )

        # 大盘资金流向历史数据
        stock_market_fund_flow_df = (
            ak.stock_market_fund_flow()
            .sort_values(by="日期", ascending=False)
            .head(10)
            .to_csv(index=False)
        )
        output = f"""
        --- 股票代码: {symbol} 全方位的资金流向数据 --- 
        ## 1.个股近10天资金流向数据
        {stock_individual_fund_flow}

        ## 2.大盘资金历史流向数据
        {stock_market_fund_flow_df}

        ## 3.行业资金流向排行（今日）
        {today_df.to_csv(index=False)}

        ## 4.行业资金流向排行（近5日）
        {five_day_df.to_csv(index=False)}

        ## 5.行业资金流向排行（近10日）
        {ten_day_df.to_csv(index=False)}
        """
        return output
    except Exception as e:
        print(f"⚠️  资金流向获取失败: {e}")
        return f"股票代码: {symbol} 资金流向获取失败。"


@tool
def get_calculate_technical_indicators(symbol: str, window_size: int = 25) -> str:
    """
    计算并返回该股票全套主流技术指标的近 window_size 日数据。

    涵盖维度:
    1. 趋势类: MA均线, EXPMA, MACD, DMI, SAR, BBI
    2. 摆动/超买超卖类: KDJ, RSI, CCI, WR, BIAS, ROC
    3. 能量/成交量类: OBV, VOL均线
    4. 路径/通道类: BOLL (布林带)

    Args:
        symbol: 股票代码
        window_size: 返回最近多少个交易日的数据。
                    - 默认 25 (约1个月): 适合大多数波段分析。
                    - 10: 适合超短线狙击。
                    - 60: 适合中期趋势研判。
                    注意: 数据越长消耗的 Token 越多，请按需选择。
    Returns:
        str: 包含上述所有指标计算结果的 CSV 格式文本。

    Use this tool when: 需要对股票进行深度的技术面诊断、寻找买卖点信号或确认趋势强度时。
    """
    start_date = (datetime.now() - timedelta(days=365 * 5)).strftime("%Y%m%d")

    try:
        hist = ak.stock_zh_a_hist(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            adjust="qfq",
        )

        # 移动平均线
        hist["MA5"] = hist["收盘"].rolling(5).mean()
        hist["MA10"] = hist["收盘"].rolling(10).mean()
        hist["MA20"] = hist["收盘"].rolling(20).mean()
        hist["MA60"] = hist["收盘"].rolling(60).mean()

        # EXPMA
        hist["EXPMA12"] = hist["收盘"].ewm(span=12, adjust=False).mean()
        hist["EXPMA50"] = hist["收盘"].ewm(span=50, adjust=False).mean()

        # SAR
        sar_values, trend = get_calculate_sar(
            high=hist["最高"],
            low=hist["最低"],
            close=hist["收盘"],
            af_step=0.02,  # 默认加速因子步长
            af_max=0.2,  # 默认最大加速因子
        )
        hist["SAR"] = sar_values
        hist["SAR_Trend"] = trend

        # BOLL
        hist["BOLLMB"] = hist["收盘"].rolling(20).mean()
        hist["BOLL_STD"] = hist["收盘"].rolling(20).std()
        hist["BOLLUP"] = hist["BOLLMB"] + 2 * hist["BOLL_STD"]
        hist["BOLLDN"] = hist["BOLLMB"] - 2 * hist["BOLL_STD"]

        # BBI
        MA2 = hist["收盘"].rolling(2).mean()
        MA4 = hist["收盘"].rolling(4).mean()
        MA8 = hist["收盘"].rolling(8).mean()
        MA16 = hist["收盘"].rolling(16).mean()
        hist["BBI"] = (MA2 + MA4 + MA8 + MA16) / 4  # BBI均线2、4、8、16日均线的平均值

        # 成交量均线
        hist["VOL5"] = hist["成交量"].rolling(5).mean()
        hist["VOL10"] = hist["成交量"].rolling(10).mean()

        # RSI
        hist["RSI6"] = get_calculate_rsi(hist["收盘"], period=6)
        hist["RSI12"] = get_calculate_rsi(hist["收盘"], period=12)
        hist["RSI24"] = get_calculate_rsi(hist["收盘"], period=24)

        # KDJ
        low_min = hist["最低"].rolling(9).min()
        high_max = hist["最高"].rolling(9).max()
        RSV = (hist["收盘"] - low_min) / (high_max - low_min) * 100
        hist["K值"] = RSV.ewm(com=2).mean()
        hist["D值"] = hist["K值"].ewm(com=2).mean()
        hist["J值"] = 3 * hist["K值"] - 2 * hist["D值"]

        # MACD
        exp12 = hist["收盘"].ewm(span=12, adjust=False).mean()
        exp26 = hist["收盘"].ewm(span=26, adjust=False).mean()
        hist["DIF"] = exp12 - exp26
        hist["DEA"] = hist["DIF"].ewm(span=9, adjust=False).mean()
        hist["MACD"] = 2 * (hist["DIF"] - hist["DEA"])

        # WR
        high_10 = hist["最高"].rolling(10).max()
        low_10 = hist["最低"].rolling(10).min()
        high_6 = hist["最高"].rolling(6).max()
        low_6 = hist["最低"].rolling(6).min()
        hist["WR6"] = (high_6 - hist["收盘"]) / (high_6 - low_6) * 100
        hist["WR10"] = (high_10 - hist["收盘"]) / (high_10 - low_10) * 100

        # DMI
        dmi_results = get_calculate_dmi(hist)
        hist["PDI"] = dmi_results["PDI"]
        hist["MDI"] = dmi_results["MDI"]
        hist["ADX"] = dmi_results["ADX"]
        hist["ADXR"] = dmi_results["ADXR"]

        # BIAS
        MA6 = hist["收盘"].rolling(6).mean()
        MA12 = hist["收盘"].rolling(12).mean()
        MA24 = hist["收盘"].rolling(24).mean()
        hist["BIAS6"] = (hist["收盘"] - MA6) / MA6 * 100
        hist["BIAS12"] = (hist["收盘"] - MA12) / MA12 * 100
        hist["BIAS24"] = (hist["收盘"] - MA24) / MA24 * 100

        # OBV
        obv_data = get_calculate_obv(hist)
        hist["OBV"] = obv_data["OBV"]
        # hist['MAOBV'] = obv_data['MAOBV']

        # CCI
        TP = (hist["最高"] + hist["最低"] + hist["收盘"]) / 3
        CCI_MA = TP.rolling(14).mean()
        CCI_MD = TP.rolling(14).apply(lambda x: np.mean(np.abs(x - np.mean(x))))
        hist["CCI"] = (TP - CCI_MA) / (0.015 * CCI_MD)

        # ROC
        hist["ROC"] = (
            (hist["收盘"] - hist["收盘"].shift(12)) / hist["收盘"].shift(12) * 100
        )
        hist["MAROC6"] = hist["ROC"].rolling(6).mean()

        output = f"""
        --- 股票代码: {symbol}  ---
        --- 深度技术指标分析 (近{window_size}日数据) ---
        
        ## 1. 趋势跟随指标 (Trend Following)
        ### 均线系统 (MA & BBI)
        * 说明: MA5>10>20为多头; BBI是多空分界线。
        {hist[['日期', '收盘', 'MA5', 'MA10', 'MA20', 'MA60', 'BBI']].tail(window_size).to_csv(index=False)}

        ### 趋势强度 (MACD & DMI & SAR)
        * 说明: MACD金叉看涨; ADX>50趋势强; 股价在SAR之上持有。
        {hist[['日期', '收盘', 'DIF', 'DEA', 'MACD', 'PDI', 'MDI', 'ADX', 'SAR']].tail(window_size).to_csv(index=False)}

        ### 轨道系统 (BOLL & EXPMA)
        * 说明: BOLL开口变盘; EXPMA金叉看涨。
        {hist[['日期', '收盘', 'BOLLUP', 'BOLLMB', 'BOLLDN', 'EXPMA12', 'EXPMA50']].tail(window_size).to_csv(index=False)}

        ## 2. 摆动/超买超卖指标 (Oscillators)
        ### KDJ & RSI & CCI
        * 说明: RSI>80/J>100超买; RSI<20/J<0超卖; CCI突破100强势。
        {hist[['日期', '收盘', 'K值', 'D值', 'J值', 'RSI6', 'RSI12', 'RSI24', 'CCI']].tail(window_size).to_csv(index=False)}

        ### WR & BIAS & ROC
        * 说明: WR>80超卖; BIAS乖离过大易回调。
        {hist[['日期', '收盘', 'WR6', 'WR10', 'BIAS6', 'BIAS12', 'ROC']].tail(window_size).to_csv(index=False)}

        ## 3. 能量指标 (Volume & Momentum)
        ### OBV & 量均线
        * 说明: 股价跌OBV涨=底背离(买入); 股价涨OBV跌=顶背离(卖出)。
        {hist[['日期', '收盘', '成交量', 'VOL5', 'VOL10', 'OBV']].tail(window_size).to_csv(index=False)}
        """
        return output

    except Exception as e:
        print(f"⚠️  技术指标计算失败: {e}")
        return f"股票代码: {symbol} 技术指标计算失败。"


# TODO: 需优化，将北向资金的接口数据只调用一次，存储到Redis中
# 然后每次调用时，从Redis中获取数据，如果Redis中没有数据，则调用接口获取数据，并存储到Redis中
@tool
def get_market_sentiment(symbol: str) -> str:
    """
    获取全方位的市场情绪，包括龙虎榜和北向资金。

    Args:
        symbol: 股票代码 (如 601899)。

    Returns:
        str: 包含龙虎榜和北向资金数据的 CSV 文本。

    Use this tool when:
        1. 股价异动时，确认是否有主力资金（游资/外资）参与。
        2. 需要判断趋势的持续性（外资持续加仓通常意味着中长期看好）。
    """
    data = {}
    start_date = (datetime.now() - timedelta(days=365 * 1)).strftime("%Y%m%d")
    try:
        try:
            # 注意：akshare 接口变动频繁，建议先在 notebook 测试
            # 这里假设用 sina 接口查个股最近上榜
            lhb_df = ak.stock_lhb_stock_statistic_em(symbol="近一年")
            lhb_df = lhb_df[lhb_df["代码"] == symbol].drop("序号", axis=1)
            if not lhb_df.empty:
                data["lhb"] = lhb_df.to_csv(index=False)
            else:
                data["lhb"] = "近一年无龙虎榜记录"
        except Exception as e:
            print(f"⚠️ 龙虎榜接口异常: {e}")
            data["lhb"] = "获取龙虎榜数据失败。"

        # 北向资金
        try:
            hk_hold = ak.stock_hsgt_stock_statistics_em(
                symbol="北向持股",
                start_date=start_date,
                end_date=end_date,
            )
            if not hk_hold.empty:
                # 1. 筛选当前股票
                hk_hold = hk_hold[hk_hold["股票代码"] == symbol]

                # 2. 【关键优化】去重！
                # akshare 这个接口有时会返回重复行，必须去重
                hk_hold = hk_hold.drop_duplicates(subset=["持股日期"])

                # 3. 【关键优化】只保留核心列，节省 Token
                # 去掉"股票代码"、"股票简称"这些废话
                # 保留: 日期, 收盘价, 涨跌, 持股数, 持股市值, 占股比
                cols = [
                    "持股日期",
                    "当日收盘价",
                    "当日涨跌幅",
                    "持股数量",
                    "持股市值",
                    "持股数量占发行股百分比",
                ]
                # 确保列存在再筛选
                valid_cols = [c for c in cols if c in hk_hold.columns]
                hk_hold = hk_hold[valid_cols]

                # 4. 取最近 10 天
                data["north_flow"] = hk_hold.head(10).to_csv(index=False)
            else:
                data["north_flow"] = "该股非陆股通标的或暂无外资持仓"
        except Exception as e:
            data["north_flow"] = "北向资金数据获取失败。"
            print(f"⚠️  北向资金获取失败: {e}")

        output = f"""
        --- 股票代码: {symbol} 市场情绪与主力动向 ---
        
        ## 1. 🐉 龙虎榜 (Smart Money)
        * 说明: 记录了顶级游资和机构的大额买卖。近期频繁上榜通常意味着股性活跃（妖股/热点）。 
        {data.get("lhb","暂无龙虎榜情况")}

        ## 2. 🌏 北向资金 (Foreign Capital)
        * 说明: 代表外资（聪明钱）的持仓态度。持续加仓=看好; 持续减仓=看空。
        {data.get("north_flow","暂无北向资金情况")}

        """
        return output
    except Exception as e:
        print(f"⚠️  市场情绪获取失败: {e}")
        return f"股票代码: {symbol} 市场情绪获取失败。"


@tool
def get_institutional_research(symbol: str) -> str:
    """
    获取机构研报评级数据，反映专业机构对该股票的未来预期。

    Args:
        symbol: 股票代码。

    Returns:
        str: 包含最近10份研报的机构名称、评级、核心观点及未来3年的盈利预测。

    Use this tool when: 需要了解市场主流机构对该股的看法、验证自己的判断是否与主流背离时。
    """
    try:
        # 1. 获取数据
        rating_df = ak.stock_research_report_em(symbol=symbol)
        if rating_df.empty:
            return f"股票代码: {symbol} 暂无近期机构研报。"

        # 2. 【关键优化】字段筛选与重命名
        # 我们只关心：谁写的(权威性)、什么评级(态度)、预测赚多少钱(估值基础)
        cols_map = {
            "日期": "Date",
            "机构": "Org",
            "东财评级": "Rating",
            "报告名称": "Title",
            "2025-盈利预测-收益": "EPS_25E",  # 缩写字段名
            "2025-盈利预测-市盈率": "PE_25E",
            "2026-盈利预测-收益": "EPS_26E",
            "2026-盈利预测-市盈率": "PE_26E",
            "2027-盈利预测-收益": "EPS_27E",
            "2027-盈利预测-市盈率": "PE_27E",
        }

        # 确保列存在
        valid_cols = [c for c in cols_map.keys() if c in rating_df.columns]
        rating_df = rating_df[valid_cols].rename(columns=cols_map)

        # 3. 【关键优化】处理报告标题，防止太长
        # 有时候标题就是最好的摘要，保留前20个字即可
        if "Title" in rating_df.columns:
            rating_df["Title"] = rating_df["Title"].apply(
                lambda x: x[:25] + "..." if len(x) > 25 else x
            )

        # 4. 取最近 10 条
        rating_df = rating_df.head(10)
        output = f"""
        --- 股票代码: {symbol} 机构研报评级 (最近10条) ---
        * 说明: 关注评级是否上调(增持->买入); 关注EPS预测是否在提升。
        {rating_df.to_csv(index=False)}
        """
        return output

    except Exception as e:
        print(f"⚠️  机构数据获取失败: {e}")
        return f"股票代码: {symbol} 机构数据获取失败: {e}"


@tool
def get_market_environment() -> str:
    """
    获取当前全市场的宏观环境数据。

    Returns:
        str: 包含大盘指数涨跌、市场涨跌家数比、涨停家数(情绪)、成交量等核心数据。

    Use this tool when:
        1. 决定**是否开仓**或**仓位大小**（大盘不好时应空仓或轻仓）。
        2. 判断大盘走势(牛/熊/震荡)或市场情绪(冰点/高潮)时。
    """
    try:
        # 大盘指数
        index_spot = ak.stock_zh_index_spot_sina()
        sh_index = index_spot[index_spot["名称"] == "上证指数"].iloc[0]
        sz_index = index_spot[index_spot["名称"] == "深证成指"].iloc[0]
        sh_data = sh_index.to_dict()
        sz_data = sz_index.to_dict()

        stock_zt_pool_em_df = ak.stock_zt_pool_em(
            date=datetime.now().strftime("%Y%m%d")
        )
        stock_zh_a_spot_em_df = ak.stock_zh_a_spot_em()
        up_stocks = stock_zh_a_spot_em_df[stock_zh_a_spot_em_df["涨跌幅"] > 0]
        # 计算市场情绪指标
        total_count = len(stock_zh_a_spot_em_df)
        up_count = len(up_stocks)
        down_count = total_count - up_count  # 简单估算，包含平盘
        zt_count = len(stock_zt_pool_em_df)

        # 计算最高连板 (妖股高度)
        highest_board = (
            stock_zt_pool_em_df["连板数"].max() if not stock_zt_pool_em_df.empty else 0
        )

        # 计算上涨比例
        up_ratio = (up_count / total_count) * 100
        output = f"""
        --- 全市场宏观环境概览 (Real-time Snapshot) ---

        ## 1. 核心指数 (Benchmarks)
        | 指数名称 | 最新价 | 涨跌幅(%) | 成交额(亿) |
        | :--- | :--- | :--- | :--- |
        | 上证指数 | {sh_data['最新价']} | {sh_data['涨跌幅']}% | {sh_data['成交额']/100000000:.1f} |
        | 深证成指 | {sz_data['最新价']} | {sz_data['涨跌幅']}% | {sz_data['成交额']/100000000:.1f} |

        ## 2. 市场总成交
        * 两市合计成交额: {(sh_data['成交额'] + sz_data['成交额'])/100000000:.1f} 亿

        ## 3. 市场情绪 (Sentiment) - ⚠️ 重点关注
        * 上涨家数: {up_count} ({up_ratio:.1f}%) vs 下跌家数: {down_count}
        * 涨停家数: {zt_count} 家 (做多情绪)
        * 最高连板: {highest_board} 板 (妖股高度)
        
        * 情绪判定说明: 
          - 上涨家数 > 3000: 普涨行情 (积极操作)
          - 涨停家数 < 20: 情绪冰点 (控制仓位)
        """
        return output
    except Exception as e:
        print(f"⚠️  市场环境获取失败: {e}")
        return f"市场环境获取失败。"


if __name__ == "__main__":
    print(get_institutional_research.invoke({"symbol": "300766"}))
