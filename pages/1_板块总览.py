"""板块总览页面 - 支持实时刷新"""
import streamlit as st
import pandas as pd
import time
from core.data_fetcher import fetch_industry_boards, fetch_concept_boards
from core.db_manager import save_boards, get_boards
from utils.market import market_status, is_trading_time

st.set_page_config(page_title="板块总览", page_icon="📊", layout="wide")
st.title("📊 板块总览")

# 市场状态
status = market_status()
color = "🟢" if "交易中" in status else "🔴"
st.sidebar.markdown(f"**市场状态**: {color} {status}")

# 自动刷新控制
col1, col2, col3, col4 = st.columns([1, 1, 1, 1])
with col1:
    board_type = st.selectbox("板块类型", ["行业板块", "概念板块"], key="board_type")
with col2:
    auto_refresh = st.checkbox("自动刷新", value=is_trading_time(), key="auto_refresh")
with col3:
    refresh_interval = st.selectbox("刷新间隔(秒)", [10, 30, 60, 120], index=1, key="refresh_interval")
with col4:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 手动刷新", key="update_boards"):
        with st.spinner("正在获取数据..."):
            try:
                if board_type == "行业板块":
                    df = fetch_industry_boards()
                else:
                    df = fetch_concept_boards()
                save_boards(df, "industry" if board_type == "行业板块" else "concept")
                st.success(f"更新完成！共 {len(df)} 个板块")
                st.rerun()
            except Exception as e:
                st.error(f"更新失败: {e}")

# 显示数据
type_key = "industry" if board_type == "行业板块" else "concept"
df = get_boards(type_key)

if df.empty:
    st.info("暂无数据，请点击上方按钮更新板块数据。")
else:
    # 涨跌统计
    up_count = len(df[df["change_pct"] > 0])
    down_count = len(df[df["change_pct"] < 0])
    flat_count = len(df[df["change_pct"] == 0])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("总板块数", len(df))
    col2.metric("上涨", up_count, delta=f"{up_count/len(df)*100:.1f}%")
    col3.metric("下跌", down_count, delta=f"-{down_count/len(df)*100:.1f}%")
    col4.metric("平盘", flat_count)

    # 搜索过滤
    search = st.text_input("🔍 搜索板块名称", "")
    if search:
        df = df[df["board_name"].str.contains(search, case=False, na=False)]

    # 显示表格
    display_df = df[["board_code", "board_name", "latest_price", "change_pct", "total_mv", "turnover_rate"]].copy()
    display_df.columns = ["代码", "板块名称", "最新价", "涨跌幅(%)", "总市值", "换手率(%)"]

    st.dataframe(
        display_df,
        use_container_width=True,
        height=600,
        column_config={
            "涨跌幅(%)": st.column_config.NumberColumn(format="%.2f"),
            "总市值": st.column_config.NumberColumn(format="%.0f"),
            "换手率(%)": st.column_config.NumberColumn(format="%.2f"),
        },
    )

# 自动刷新
if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()
