"""A股板块监控 - Streamlit 主入口"""
import streamlit as st
from core.db_manager import init_db

# 页面配置
st.set_page_config(
    page_title="A股板块监控",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 初始化数据库
init_db()

# 首页
st.title("📈 A股板块监控系统")
st.markdown("---")

st.markdown("""
### 功能说明

- **板块总览**：查看行业/概念板块涨跌幅排名
- **资金流向**：查看各板块主力资金流入/流出情况
- **K线分析**：K线图 + MACD/KDJ/RSI等技术指标 + 自动分析总结
- **新闻公告**：板块相关最新新闻

### 使用说明

1. 首次使用请先到 **板块总览** 页面点击"更新数据"按钮采集板块列表
2. 然后到 **K线分析** 页面选择板块并采集K线数据
3. 到 **资金流向** 页面采集资金流向数据
4. 后续可使用定时任务或手动更新保持数据最新
""")

st.sidebar.success("选择页面开始使用")
