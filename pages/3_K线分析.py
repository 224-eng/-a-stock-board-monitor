"""K线分析页面 - ECharts K线图 + 技术指标 + 分析总结"""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from core.data_fetcher import fetch_board_kline
from core.db_manager import get_boards, save_kline, get_kline
from core.data_processor import calc_all_indicators, generate_analysis_summary, format_amount
from utils.market import market_status, is_trading_time

st.set_page_config(page_title="K线分析", page_icon="📉", layout="wide")
st.title("📉 K线分析")

# 市场状态
status = market_status()
color = "🟢" if "交易中" in status else "🔴"
st.sidebar.markdown(f"**市场状态**: {color} {status}")

# 获取板块列表
boards_df = get_boards()
if boards_df.empty:
    st.warning("请先到「板块总览」页面更新板块数据。")
    st.stop()

# 操作区
col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
with col1:
    board_options = dict(zip(boards_df["board_name"], boards_df["board_code"]))
    selected_name = st.selectbox("选择板块", list(board_options.keys()), key="kline_board")
    selected_code = board_options[selected_name]

with col2:
    period = st.selectbox("K线周期", ["日k", "周k", "月k"], key="kline_period")

with col3:
    days = st.selectbox("数据范围", [90, 180, 365, 730], index=1, key="kline_days")

with col4:
    auto_refresh = st.checkbox("实时刷新", value=is_trading_time(), key="kline_auto_refresh")

# 更新数据按钮
if st.button("🔄 获取K线数据", key="update_kline"):
    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")
    with st.spinner(f"正在获取 {selected_name} 的K线数据..."):
        try:
            df = fetch_board_kline(selected_name, period, start_date, end_date)
            if not df.empty:
                save_kline(df, selected_code)
                st.success(f"获取到 {len(df)} 条K线数据")
                st.rerun()
            else:
                st.warning("未获取到数据")
        except Exception as e:
            st.error(f"获取失败: {e}")

# 加载并展示数据
kline_df = get_kline(selected_code, days)

if kline_df.empty:
    st.info("暂无K线数据，请点击上方按钮获取。")
    st.stop()

# 计算技术指标
kline_df = calc_all_indicators(kline_df)

# 最新行情摘要
latest = kline_df.iloc[-1]

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("最新收盘", f"{latest['close']:.2f}", delta=f"{latest.get('change_pct', 0):.2f}%")
col2.metric("最高", f"{latest['high']:.2f}")
col3.metric("最低", f"{latest['low']:.2f}")
col4.metric("成交额", format_amount(latest.get("amount", 0)))
col5.metric("换手率", f"{latest.get('turnover_rate', 0):.2f}%")

st.markdown("---")

# 技术分析总结
summary = generate_analysis_summary(kline_df)
st.subheader("📝 技术分析总结")
st.info(summary)

st.markdown("---")

# ECharts K线图
try:
    from streamlit_echarts import st_echarts

    dates = kline_df["trade_date"].tolist()
    ohlc = kline_df[["open", "close", "low", "high"]].values.tolist()
    volumes = kline_df["volume"].tolist()
    macd_values = kline_df["MACD"].fillna(0).tolist()
    dif_values = kline_df["DIF"].fillna(0).tolist()
    dea_values = kline_df["DEA"].fillna(0).tolist()

    option = {
        "backgroundColor": "#fff",
        "animation": False,
        "legend": {
            "top": 10, "left": "center",
            "data": ["K线", "MA5", "MA10", "MA20", "MA60"],
        },
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "cross"}},
        "grid": [
            {"left": "8%", "right": "3%", "top": "12%", "height": "45%"},
            {"left": "8%", "right": "3%", "top": "62%", "height": "13%"},
            {"left": "8%", "right": "3%", "top": "80%", "height": "13%"},
        ],
        "xAxis": [
            {"type": "category", "data": dates, "gridIndex": 0, "axisLabel": {"show": False}},
            {"type": "category", "data": dates, "gridIndex": 1, "axisLabel": {"show": False}},
            {"type": "category", "data": dates, "gridIndex": 2, "axisLabel": {"rotate": 45, "fontSize": 10}},
        ],
        "yAxis": [
            {"scale": True, "gridIndex": 0, "splitArea": {"show": True}},
            {"scale": True, "gridIndex": 1, "splitNumber": 2},
            {"scale": True, "gridIndex": 2, "splitNumber": 2},
        ],
        "dataZoom": [
            {"type": "inside", "xAxisIndex": [0, 1, 2], "start": max(0, 100 - 9000 / len(dates)), "end": 100},
            {"type": "slider", "xAxisIndex": [0, 1, 2], "top": "96%", "height": 20, "start": max(0, 100 - 9000 / len(dates)), "end": 100},
        ],
        "series": [
            {
                "name": "K线", "type": "candlestick", "data": ohlc,
                "xAxisIndex": 0, "yAxisIndex": 0,
                "itemStyle": {"color": "#ef5350", "color0": "#26a69a", "borderColor": "#ef5350", "borderColor0": "#26a69a"},
            },
        ],
    }

    # MA线
    ma_colors = {"MA5": "#ff9800", "MA10": "#2196f3", "MA20": "#9c27b0", "MA60": "#4caf50"}
    for ma_name, color in ma_colors.items():
        if ma_name in kline_df.columns:
            ma_data = kline_df[ma_name].where(kline_df[ma_name].notna(), None).tolist()
            option["series"].append({
                "name": ma_name, "type": "line", "data": ma_data,
                "xAxisIndex": 0, "yAxisIndex": 0, "smooth": True,
                "lineStyle": {"width": 1}, "symbol": "none", "itemStyle": {"color": color},
            })

    # 成交量
    vol_colors = ["#ef5350" if kline_df.iloc[i]["close"] >= kline_df.iloc[i]["open"] else "#26a69a" for i in range(len(kline_df))]
    option["series"].append({
        "name": "成交量", "type": "bar", "data": volumes,
        "xAxisIndex": 1, "yAxisIndex": 1,
        "itemStyle": {"color": lambda params: vol_colors[params["dataIndex"]]},
    })

    # MACD
    option["series"].append({
        "name": "MACD", "type": "bar",
        "data": [{"value": v, "itemStyle": {"color": "#ef5350" if v >= 0 else "#26a69a"}} for v in macd_values],
        "xAxisIndex": 2, "yAxisIndex": 2,
    })
    option["series"].append({
        "name": "DIF", "type": "line", "data": dif_values,
        "xAxisIndex": 2, "yAxisIndex": 2,
        "lineStyle": {"width": 1}, "symbol": "none", "itemStyle": {"color": "#ff9800"},
    })
    option["series"].append({
        "name": "DEA", "type": "line", "data": dea_values,
        "xAxisIndex": 2, "yAxisIndex": 2,
        "lineStyle": {"width": 1}, "symbol": "none", "itemStyle": {"color": "#2196f3"},
    })

    st.subheader(f"📈 {selected_name} K线图")
    st_echarts(option, height="800px")

except ImportError:
    st.warning("streamlit-echarts 未安装，使用Plotly替代展示。")
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=[0.6, 0.2, 0.2])

    fig.add_trace(go.Candlestick(
        x=kline_df["trade_date"], open=kline_df["open"], high=kline_df["high"],
        low=kline_df["low"], close=kline_df["close"], name="K线",
    ), row=1, col=1)

    for ma in ["MA5", "MA10", "MA20", "MA60"]:
        if ma in kline_df.columns:
            fig.add_trace(go.Scatter(x=kline_df["trade_date"], y=kline_df[ma], name=ma, line=dict(width=1)), row=1, col=1)

    colors = ["red" if v >= 0 else "green" for v in kline_df["MACD"].fillna(0)]
    fig.add_trace(go.Bar(x=kline_df["trade_date"], y=kline_df["MACD"], name="MACD", marker_color=colors), row=2, col=1)
    fig.add_trace(go.Scatter(x=kline_df["trade_date"], y=kline_df["DIF"], name="DIF", line=dict(width=1, color="orange")), row=2, col=1)
    fig.add_trace(go.Scatter(x=kline_df["trade_date"], y=kline_df["DEA"], name="DEA", line=dict(width=1, color="blue")), row=2, col=1)

    vol_colors = ["red" if kline_df.iloc[i]["close"] >= kline_df.iloc[i]["open"] else "green" for i in range(len(kline_df))]
    fig.add_trace(go.Bar(x=kline_df["trade_date"], y=kline_df["volume"], name="成交量", marker_color=vol_colors), row=3, col=1)

    fig.update_layout(height=800, xaxis_rangeslider_visible=False, showlegend=True)
    st.plotly_chart(fig, use_container_width=True)

# 自动刷新
if auto_refresh:
    import time
    time.sleep(30)
    st.rerun()
