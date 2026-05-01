"""资金流向页面 - 支持实时刷新"""
import streamlit as st
import pandas as pd
import time
from core.data_fetcher import fetch_fund_flow
from core.db_manager import save_fund_flow, get_fund_flow
from utils.market import market_status, is_trading_time

st.set_page_config(page_title="资金流向", page_icon="💰", layout="wide")
st.title("💰 板块资金流向")

# 市场状态
status = market_status()
color = "🟢" if "交易中" in status else "🔴"
st.sidebar.markdown(f"**市场状态**: {color} {status}")

# 操作区
col1, col2, col3, col4 = st.columns([1, 1, 1, 1])
with col1:
    flow_type = st.selectbox("板块类型", ["行业板块", "概念板块"], key="flow_type")
with col2:
    auto_refresh = st.checkbox("自动刷新", value=is_trading_time(), key="fund_auto_refresh")
with col3:
    refresh_interval = st.selectbox("刷新间隔(秒)", [10, 30, 60, 120], index=1, key="fund_refresh_interval")
with col4:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 手动刷新", key="update_fund"):
        with st.spinner("正在获取资金流向数据..."):
            try:
                bt = "concept" if flow_type == "概念板块" else "industry"
                df = fetch_fund_flow(bt)
                if not df.empty:
                    save_fund_flow(df)
                    st.success(f"更新完成！共 {len(df)} 条数据")
                    st.rerun()
                else:
                    st.warning("未获取到数据")
            except Exception as e:
                st.error(f"更新失败: {e}")

# 获取数据
fund_df = get_fund_flow(limit=200)

if fund_df.empty:
    st.info("暂无资金流向数据，请点击上方按钮更新。")
    st.stop()

# 板块名称映射
fund_df = fund_df.rename(columns={"board_code": "板块名称"})

# 检测是否有详细数据（超大单/大单等）
has_detail = fund_df["super_large_net"].abs().sum() > 0

# 统计指标
col1, col2, col3, col4 = st.columns(4)
inflow_total = fund_df["main_net_inflow"].sum()
inflow_count = len(fund_df[fund_df["main_net_inflow"] > 0])
outflow_count = len(fund_df[fund_df["main_net_inflow"] < 0])
col1.metric("净流入总额(亿)", f"{inflow_total:.2f}")
col2.metric("净流入板块数", inflow_count)
col3.metric("净流出板块数", outflow_count)
if not fund_df.empty:
    top_board = fund_df.iloc[0]["板块名称"]
    col4.metric("净流入最大", top_board)

st.markdown("---")

tab1, tab2 = st.tabs(["📊 排名表格", "📈 可视化"])

with tab1:
    search = st.text_input("🔍 搜索板块", "", key="fund_search")
    display_df = fund_df.copy()
    if search:
        display_df = display_df[display_df["板块名称"].str.contains(search, case=False, na=False)]

    # 根据数据可用性选择显示列
    if has_detail:
        show_cols = ["板块名称", "main_net_inflow", "main_net_pct", "super_large_net", "large_net", "medium_net", "small_net", "change_pct"]
        col_rename = {
            "板块名称": "板块名称",
            "main_net_inflow": "主力净流入(亿)",
            "main_net_pct": "主力净占比(%)",
            "super_large_net": "超大单(亿)",
            "large_net": "大单(亿)",
            "medium_net": "中单(亿)",
            "small_net": "小单(亿)",
            "change_pct": "涨跌幅(%)",
        }
    else:
        show_cols = ["板块名称", "main_net_inflow", "change_pct"]
        col_rename = {
            "板块名称": "板块名称",
            "main_net_inflow": "净流入(亿)",
            "change_pct": "涨跌幅(%)",
        }

    show_cols = [c for c in show_cols if c in display_df.columns]
    table_df = display_df[show_cols].rename(columns=col_rename)

    st.dataframe(
        table_df,
        use_container_width=True,
        height=600,
        column_config={col: st.column_config.NumberColumn(format="%.2f") for col in table_df.columns if col != "板块名称"},
    )

    if not has_detail:
        st.info("💡 当前数据源仅提供净流入总额。部署到服务器后，东方财富API可提供超大单/大单/中单/小单的详细 breakdown。")

with tab2:
    top_n = st.slider("显示前N个板块", 10, 50, 20, key="fund_top_n")

    top_inflow = fund_df.nlargest(top_n, "main_net_inflow")
    top_outflow = fund_df.nsmallest(top_n, "main_net_inflow")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader(f"🔴 净流入 Top {top_n}")
        import plotly.express as px
        fig_in = px.bar(
            top_inflow, x="main_net_inflow", y="板块名称", orientation="h",
            color="main_net_inflow", color_continuous_scale=["#ffcccc", "#ff0000"],
        )
        fig_in.update_layout(height=600, yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_in, use_container_width=True)

    with col2:
        st.subheader(f"🟢 净流出 Top {top_n}")
        fig_out = px.bar(
            top_outflow, x="main_net_inflow", y="板块名称", orientation="h",
            color="main_net_inflow", color_continuous_scale=["#00ff00", "#ccffcc"],
        )
        fig_out.update_layout(height=600, yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_out, use_container_width=True)

# 自动刷新
if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()
