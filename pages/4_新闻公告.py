"""新闻公告页面 - 使用新浪财经API"""
import streamlit as st
import pandas as pd
import urllib.parse
from datetime import datetime
from utils.market import market_status

st.set_page_config(page_title="新闻公告", page_icon="📰", layout="wide")
st.title("📰 板块新闻公告")

# 市场状态
status = market_status()
color = "🟢" if "交易中" in status else "🔴"
st.sidebar.markdown(f"**市场状态**: {color} {status}")


def fetch_sina_news(keyword: str = None, num: int = 20) -> list:
    """从新浪财经获取新闻"""
    import requests
    import re
    from utils.logger import logger

    session = requests.Session()
    session.trust_env = False
    proxies = {"http": "", "https": ""}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://finance.sina.com.cn/",
    }

    news_list = []

    if keyword:
        # 搜索关键词相关新闻
        encoded = urllib.parse.quote(keyword)
        url = f"https://search.sina.com.cn/news?q={encoded}&range=all&c=news&sort=time&num={num}"
        try:
            resp = session.get(url, headers=headers, proxies=proxies, timeout=15)
            resp.encoding = "utf-8"
            text = resp.text
            # 解析搜索结果
            pattern = r'<h2><a[^>]*href="([^"]*)"[^>]*>(.*?)</a>'
            matches = re.findall(pattern, text)
            for link, title in matches:
                title = re.sub(r'<[^>]+>', '', title).strip()
                if title:
                    news_list.append({
                        "title": title,
                        "url": link,
                        "source": "新浪财经",
                        "time": datetime.now().strftime("%Y-%m-%d"),
                    })
        except Exception as e:
            logger.warning(f"新浪搜索新闻失败: {e}")

    # 获取财经频道滚动新闻
    if not news_list or len(news_list) < 5:
        try:
            url = "https://feed.mix.sina.com.cn/api/roll/get?pageid=153&lid=2516&k=&num=50&page=1"
            resp = session.get(url, headers=headers, proxies=proxies, timeout=15)
            data = resp.json()
            items = data.get("result", {}).get("data", [])
            for item in items:
                title = item.get("title", "")
                if not title:
                    continue
                ctime = int(item.get("ctime", 0))
                time_str = datetime.fromtimestamp(ctime).strftime("%Y-%m-%d %H:%M") if ctime else ""
                news_list.append({
                    "title": title,
                    "url": item.get("url", ""),
                    "source": item.get("media_name", "新浪财经"),
                    "time": time_str,
                })
        except Exception as e:
            logger.warning(f"新浪滚动新闻失败: {e}")

    return news_list[:num]


def fetch_board_news(board_name: str) -> list:
    """获取板块相关新闻"""
    return fetch_sina_news(keyword=board_name, num=15)


# 操作区
col1, col2 = st.columns([1, 2])
with col1:
    news_type = st.selectbox("新闻类型", ["财经要闻", "板块搜索"], key="news_type")

board_name = None
if news_type == "板块搜索":
    board_name = st.text_input("输入板块名称搜索相关新闻", "半导体", key="news_keyword")

if st.button("🔄 获取新闻", key="update_news"):
    with st.spinner("正在获取新闻..."):
        try:
            if news_type == "板块搜索" and board_name:
                news_list = fetch_board_news(board_name)
            else:
                news_list = fetch_sina_news()

            if news_list:
                st.session_state["news_list"] = news_list
                st.success(f"获取到 {len(news_list)} 条新闻")
            else:
                st.warning("未获取到新闻")
        except Exception as e:
            st.error(f"获取失败: {e}")

# 显示新闻
news_list = st.session_state.get("news_list", [])

if not news_list:
    # 默认加载财经要闻
    with st.spinner("加载中..."):
        news_list = fetch_sina_news()
        st.session_state["news_list"] = news_list

if news_list:
    for news in news_list:
        title = news.get("title", "")
        source = news.get("source", "")
        time_str = news.get("time", "")
        url = news.get("url", "")

        col1, col2 = st.columns([4, 1])
        with col1:
            if url:
                st.markdown(f"**[{title}]({url})**")
            else:
                st.markdown(f"**{title}**")
        with col2:
            st.caption(f"{source} | {time_str}")
        st.divider()
else:
    st.info("暂无新闻，请点击上方按钮获取。")
