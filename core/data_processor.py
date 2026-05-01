"""数据处理模块 - 技术指标计算和分析总结"""
import pandas as pd
from utils.logger import logger


def calc_ma(df: pd.DataFrame, periods: list[int] = [5, 10, 20, 60]) -> pd.DataFrame:
    """计算移动平均线"""
    for p in periods:
        df[f"MA{p}"] = df["close"].rolling(window=p).mean()
    return df


def calc_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """计算MACD"""
    ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
    df["DIF"] = ema_fast - ema_slow
    df["DEA"] = df["DIF"].ewm(span=signal, adjust=False).mean()
    df["MACD"] = 2 * (df["DIF"] - df["DEA"])
    return df


def calc_kdj(df: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
    """计算KDJ"""
    low_n = df["low"].rolling(window=n).min()
    high_n = df["high"].rolling(window=n).max()
    rsv = (df["close"] - low_n) / (high_n - low_n) * 100
    rsv = rsv.fillna(50)

    k = pd.Series(50.0, index=df.index, dtype=float)
    d = pd.Series(50.0, index=df.index, dtype=float)

    for i in range(1, len(df)):
        k.iloc[i] = (m1 - 1) / m1 * k.iloc[i - 1] + 1 / m1 * rsv.iloc[i]
        d.iloc[i] = (m2 - 1) / m2 * d.iloc[i - 1] + 1 / m2 * k.iloc[i]

    df["K"] = k
    df["D"] = d
    df["J"] = 3 * k - 2 * d
    return df


def calc_rsi(df: pd.DataFrame, periods: list[int] = [6, 12, 24]) -> pd.DataFrame:
    """计算RSI"""
    delta = df["close"].diff()
    for p in periods:
        gain = delta.where(delta > 0, 0).rolling(window=p).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=p).mean()
        rs = gain / loss
        df[f"RSI{p}"] = 100 - (100 / (1 + rs))
    return df


def calc_boll(df: pd.DataFrame, n: int = 20, k: int = 2) -> pd.DataFrame:
    """计算布林带"""
    df["BOLL_MID"] = df["close"].rolling(window=n).mean()
    std = df["close"].rolling(window=n).std()
    df["BOLL_UP"] = df["BOLL_MID"] + k * std
    df["BOLL_LOW"] = df["BOLL_MID"] - k * std
    return df


def normalize_kline_columns(df: pd.DataFrame) -> pd.DataFrame:
    """标准化K线列名（中文→英文）"""
    col_map = {
        "日期": "date", "开盘": "open", "收盘": "close",
        "最高": "high", "最低": "low", "成交量": "volume",
        "成交额": "amount", "振幅": "amplitude",
        "涨跌幅": "change_pct", "涨跌额": "change_amt", "换手率": "turnover_rate",
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    return df


def calc_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """计算所有技术指标"""
    df = df.copy()
    df = normalize_kline_columns(df)
    df = calc_ma(df)
    df = calc_macd(df)
    df = calc_kdj(df)
    df = calc_rsi(df)
    df = calc_boll(df)
    return df


def generate_analysis_summary(df: pd.DataFrame) -> str:
    """生成技术分析文字总结（客观平衡，区分多空信号）"""
    if df.empty or len(df) < 30:
        return "数据不足，无法生成分析总结。"

    latest = df.iloc[-1]
    prev = df.iloc[-2]
    close = latest["close"]

    bullish = []  # 多头信号
    bearish = []  # 空头信号
    neutral = []  # 中性描述

    # ============ 1. MACD分析 ============
    dif = latest.get("DIF", 0)
    dea = latest.get("DEA", 0)
    prev_dif = prev.get("DIF", 0)
    prev_dea = prev.get("DEA", 0)
    macd_val = latest.get("MACD", 0)
    prev_macd = prev.get("MACD", 0)

    # 金叉/死叉
    if dif > dea and prev_dif <= prev_dea:
        bullish.append("MACD刚形成金叉")
    elif dif < dea and prev_dif >= prev_dea:
        bearish.append("MACD刚形成死叉")

    # 零轴位置
    if dif > 0 and dea > 0:
        neutral.append("MACD双线在零轴上方")
    elif dif < 0 and dea < 0:
        neutral.append("MACD双线在零轴下方")
    elif dif > 0 > dea or dif < 0 < dea:
        neutral.append("MACD双线在零轴附近交织")

    # 柱状图动能
    if macd_val > 0 and macd_val > prev_macd:
        bullish.append("MACD红柱放大，多头动能增强")
    elif macd_val > 0 and macd_val < prev_macd:
        bearish.append("MACD红柱缩小，多头动能衰减")
    elif macd_val < 0 and macd_val < prev_macd:
        bearish.append("MACD绿柱放大，空头动能增强")
    elif macd_val < 0 and macd_val > prev_macd:
        bullish.append("MACD绿柱缩小，空头动能衰减")

    # ============ 2. KDJ分析 ============
    k = latest.get("K", 50)
    d = latest.get("D", 50)
    j = latest.get("J", 50)
    prev_k = prev.get("K", 50)
    prev_d = prev.get("D", 50)

    if k > 80 and d > 80:
        bearish.append(f"KDJ超买（K={k:.0f}, J={j:.0f}），短期回调概率大")
    elif k < 20 and d < 20:
        bullish.append(f"KDJ超卖（K={k:.0f}, J={j:.0f}），短期反弹概率大")

    if k > d and prev_k <= prev_d and k < 80:
        bullish.append("KDJ金叉")
    elif k < d and prev_k >= prev_d and k > 20:
        bearish.append("KDJ死叉")

    # ============ 3. RSI分析 ============
    rsi6 = latest.get("RSI6", 50)
    if rsi6 > 80:
        bearish.append(f"RSI6={rsi6:.0f}，严重超买")
    elif rsi6 > 70:
        bearish.append(f"RSI6={rsi6:.0f}，进入超买区")
    elif rsi6 < 20:
        bullish.append(f"RSI6={rsi6:.0f}，严重超卖")
    elif rsi6 < 30:
        bullish.append(f"RSI6={rsi6:.0f}，进入超卖区")
    else:
        neutral.append(f"RSI6={rsi6:.0f}，处于中性区间")

    # ============ 4. 布林带分析 ============
    boll_up = latest.get("BOLL_UP", close)
    boll_low = latest.get("BOLL_LOW", close)
    boll_mid = latest.get("BOLL_MID", close)

    if pd.notna(boll_up) and pd.notna(boll_low):
        boll_width = (boll_up - boll_low) / boll_mid * 100 if boll_mid else 0
        if close > boll_up:
            bearish.append("价格突破布林上轨，偏离度较大，有回归压力")
        elif close < boll_low:
            bullish.append("价格跌破布林下轨，偏离度较大，有回归动力")
        elif close > boll_mid:
            neutral.append("价格在布林中轨上方运行")
        else:
            neutral.append("价格在布林中轨下方运行")

        if boll_width < 5:
            neutral.append("布林带收窄，变盘信号")
        elif boll_width > 15:
            neutral.append("布林带开口较大，波动剧烈")

    # ============ 5. 均线分析 ============
    ma5 = latest.get("MA5")
    ma10 = latest.get("MA10")
    ma20 = latest.get("MA20")
    ma60 = latest.get("MA60")

    if all(pd.notna(v) for v in [ma5, ma10, ma20]):
        if ma5 > ma10 > ma20:
            bullish.append("短期均线多头排列（MA5>MA10>MA20）")
        elif ma5 < ma10 < ma20:
            bearish.append("短期均线空头排列（MA5<MA10<MA20）")

        if close > ma5 and close > ma20:
            bullish.append("价格站在MA5和MA20之上")
        elif close < ma5 and close < ma20:
            bearish.append("价格跌破MA5和MA20")

    if all(pd.notna(v) for v in [ma20, ma60]):
        if ma20 > ma60:
            bullish.append("MA20在MA60上方，中期趋势偏多")
        elif ma20 < ma60:
            bearish.append("MA20在MA60下方，中期趋势偏空")

    # ============ 6. 成交量分析 ============
    vol = latest.get("volume", 0)
    avg_vol = df["volume"].tail(20).mean() if "volume" in df.columns else 0
    if avg_vol > 0:
        vol_ratio = vol / avg_vol
        if vol_ratio > 2:
            neutral.append(f"成交量是20日均量的{vol_ratio:.1f}倍，放量明显")
        elif vol_ratio > 1.5:
            neutral.append(f"成交量温和放量（{vol_ratio:.1f}倍均量）")
        elif vol_ratio < 0.5:
            neutral.append(f"成交量萎缩（{vol_ratio:.1f}倍均量），市场观望")

    # ============ 综合判断 ============
    bull_count = len(bullish)
    bear_count = len(bearish)

    parts = []

    # 综合评级
    if bull_count > bear_count + 2:
        parts.append("【综合：偏多】")
    elif bear_count > bull_count + 2:
        parts.append("【综合：偏空】")
    elif bull_count > bear_count:
        parts.append("【综合：中性偏多】")
    elif bear_count > bull_count:
        parts.append("【综合：中性偏空】")
    else:
        parts.append("【综合：中性震荡】")

    # 列出信号
    if bullish:
        parts.append("多头信号：" + "；".join(bullish))
    if bearish:
        parts.append("空头信号：" + "；".join(bearish))
    if neutral:
        parts.append("其他：" + "；".join(neutral))

    # 风险提示
    warnings = []
    if k > 80 or rsi6 > 70:
        warnings.append("多项指标显示超买，追高风险较大")
    if k < 20 or rsi6 < 30:
        warnings.append("多项指标显示超卖，但弱势中反弹力度需观察")
    if bear_count > bull_count:
        warnings.append("空头信号多于多头，短期宜谨慎")
    if bull_count > bear_count and bear_count > 0:
        warnings.append("虽偏多但存在分歧信号，注意仓位控制")

    if warnings:
        parts.append("⚠ " + "；".join(warnings))

    return "\n".join(parts)


def format_amount(val: float) -> str:
    """格式化金额显示"""
    if pd.isna(val):
        return "-"
    if abs(val) >= 1e8:
        return f"{val / 1e8:.2f}亿"
    elif abs(val) >= 1e4:
        return f"{val / 1e4:.2f}万"
    else:
        return f"{val:.2f}"
