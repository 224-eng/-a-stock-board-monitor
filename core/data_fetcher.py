"""数据采集模块 - 多数据源支持（AKShare + 新浪/腾讯API）"""
import json
import os
import re
import time
import requests
import pandas as pd
from utils.retry import retry_call
from utils.logger import logger

# 强制绕过系统代理
os.environ["NO_PROXY"] = "*"
os.environ["no_proxy"] = "*"

# ============ 通用HTTP工具 ============

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)
SESSION.trust_env = False  # 不使用系统代理

NO_PROXY_DICT = {"http": "", "https": ""}


def _get(url, params=None, **kwargs):
    """统一的GET请求，绕过系统代理"""
    kwargs.setdefault("timeout", 15)
    kwargs.setdefault("proxies", NO_PROXY_DICT)
    return SESSION.get(url, params=params, **kwargs)


# ============ 新浪财经API（稳定可靠） ============

def fetch_industry_boards_sina() -> pd.DataFrame:
    """通过新浪财经API获取行业板块实时行情"""
    logger.info("通过新浪API获取行业板块...")
    url = "https://vip.stock.finance.sina.com.cn/q/view/newSinaHy.php"
    resp = _get(url, headers={"Referer": "https://finance.sina.com.cn/"})
    text = resp.text

    # 解析JS变量赋值格式
    match = re.search(r'\{(.+)\}', text, re.DOTALL)
    if not match:
        raise ValueError("无法解析新浪行业板块数据")

    records = []
    for item in re.finditer(r'"(\w+)":"([^"]+)"', match.group(1)):
        code = item.group(1)
        fields = item.group(2).split(",")
        if len(fields) >= 8:
            records.append({
                "板块代码": code,
                "板块名称": fields[1],
                "最新价": float(fields[2]) if fields[2] else 0,
                "涨跌幅": float(fields[4]) if fields[4] else 0,
                "成交量": float(fields[6]) if fields[6] else 0,
                "成交额": float(fields[7]) if fields[7] else 0,
            })

    df = pd.DataFrame(records)
    logger.info(f"新浪API获取到 {len(df)} 个行业板块")
    return df


# ============ 东方财富API（数据最全） ============

def _em_api(url, params):
    """东方财富API通用调用"""
    params.setdefault("ut", "bd1d9ddb04089700cf9c27f6f7426281")
    params.setdefault("fltt", 2)
    params.setdefault("invt", 2)
    resp = _get(url, params=params, headers={
        "Referer": "https://data.eastmoney.com/",
        **HEADERS,
    })
    data = resp.json()
    if "data" not in data or data["data"] is None:
        raise ValueError(f"东方财富API返回异常: {data}")
    items = data["data"].get("diff", [])
    return pd.DataFrame(items)


def fetch_industry_boards_em() -> pd.DataFrame:
    """通过东方财富API获取行业板块实时行情"""
    logger.info("通过东方财富API获取行业板块...")
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": 1, "pz": 500, "po": 1, "np": 1,
        "fid": "f3",
        "fs": "m:90+t:2+f:!50",
        "fields": "f2,f3,f4,f5,f6,f7,f8,f12,f14,f20,f104,f105",
    }
    df = _em_api(url, params)
    df = df.rename(columns={
        "f12": "板块代码", "f14": "板块名称",
        "f2": "最新价", "f3": "涨跌幅", "f4": "涨跌额",
        "f5": "成交量", "f6": "成交额", "f7": "振幅",
        "f8": "换手率", "f20": "总市值",
        "f104": "上涨家数", "f105": "下跌家数",
    })
    logger.info(f"东方财富API获取到 {len(df)} 个行业板块")
    return df


def fetch_concept_boards_em() -> pd.DataFrame:
    """通过东方财富API获取概念板块实时行情"""
    logger.info("通过东方财富API获取概念板块...")
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": 1, "pz": 500, "po": 1, "np": 1,
        "fid": "f3",
        "fs": "m:90+t:3+f:!50",
        "fields": "f2,f3,f4,f5,f6,f7,f8,f12,f14,f20,f104,f105",
    }
    df = _em_api(url, params)
    df = df.rename(columns={
        "f12": "板块代码", "f14": "板块名称",
        "f2": "最新价", "f3": "涨跌幅", "f4": "涨跌额",
        "f5": "成交量", "f6": "成交额", "f7": "振幅",
        "f8": "换手率", "f20": "总市值",
        "f104": "上涨家数", "f105": "下跌家数",
    })
    logger.info(f"东方财富API获取到 {len(df)} 个概念板块")
    return df


# ============ 资金流向 ============

def fetch_fund_flow_em() -> pd.DataFrame:
    """通过东方财富API获取行业板块资金流向"""
    logger.info("通过东方财富API获取资金流向...")
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": 1, "pz": 500, "po": 1, "np": 1,
        "fid": "f62",
        "fs": "m:90+t:2+f:!50",
        "fields": "f2,f3,f12,f14,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87",
    }
    df = _em_api(url, params)
    df = df.rename(columns={
        "f12": "板块代码", "f14": "板块名称",
        "f2": "最新价", "f3": "涨跌幅",
        "f62": "主力净流入", "f184": "主力净占比",
        "f66": "超大单净流入", "f69": "超大单净占比",
        "f72": "大单净流入", "f75": "大单净占比",
        "f78": "中单净流入", "f81": "中单净占比",
        "f84": "小单净流入", "f87": "小单净占比",
    })
    logger.info(f"东方财富API获取到 {len(df)} 条资金流向数据")
    return df


def fetch_concept_fund_flow_em() -> pd.DataFrame:
    """通过东方财富API获取概念板块资金流向"""
    logger.info("通过东方财富API获取概念板块资金流向...")
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": 1, "pz": 500, "po": 1, "np": 1,
        "fid": "f62",
        "fs": "m:90+t:3+f:!50",
        "fields": "f2,f3,f12,f14,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87",
    }
    df = _em_api(url, params)
    df = df.rename(columns={
        "f12": "板块代码", "f14": "板块名称",
        "f2": "最新价", "f3": "涨跌幅",
        "f62": "主力净流入", "f184": "主力净占比",
        "f66": "超大单净流入", "f69": "超大单净占比",
        "f72": "大单净流入", "f75": "大单净占比",
        "f78": "中单净流入", "f81": "中单净占比",
        "f84": "小单净流入", "f87": "小单净占比",
    })
    logger.info(f"东方财富API获取到 {len(df)} 条概念板块资金流向")
    return df


# ============ 板块代码搜索 ============

def search_board_code(board_name: str) -> str:
    """通过东方财富搜索API获取板块BK代码"""
    import urllib.parse
    encoded = urllib.parse.quote(board_name)
    url = f"https://searchapi.eastmoney.com/api/suggest/get?input={encoded}&type=14&token=D43BF722C8E33BDC906FB84D85E326E8&count=5"
    resp = _get(url)
    data = resp.json()
    results = data.get("QuotationCodeTable", {}).get("Data", [])
    for item in results:
        if item.get("Classify") == "BK" and item.get("SecurityTypeName") == "板块":
            code = item.get("Code", "")
            logger.info(f"搜索到 {board_name} -> {code}")
            return code
    raise ValueError(f"未找到板块: {board_name}")


# ============ K线数据 ============

def fetch_board_kline_em(symbol: str, period: str = "101",
                         start_date: str = "20240101",
                         end_date: str = "20261231") -> pd.DataFrame:
    """通过东方财富API获取板块K线数据

    Args:
        symbol: 板块代码（BK开头）或板块名称
        period: 101=日K, 102=周K, 103=月K
    """
    # 如果不是BK代码，尝试搜索
    if not symbol.startswith("BK"):
        symbol = search_board_code(symbol)

    logger.info(f"通过东方财富API获取 {symbol} 的K线数据...")
    url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "secid": f"90.{symbol}",
        "fields1": "f1,f2,f3,f4,f5,f6,f7,f8",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
        "klt": period,
        "fqt": 1,
        "beg": start_date,
        "end": end_date,
    }
    resp = _get(url, params=params, headers={"Referer": "https://quote.eastmoney.com/"})
    data = resp.json()

    if "data" not in data or data["data"] is None:
        raise ValueError(f"K线数据获取失败: {symbol}")

    klines = data["data"].get("klines", [])
    records = []
    for line in klines:
        fields = line.split(",")
        if len(fields) >= 11:
            records.append({
                "日期": fields[0],
                "开盘": float(fields[1]),
                "收盘": float(fields[2]),
                "最高": float(fields[3]),
                "最低": float(fields[4]),
                "成交量": float(fields[5]),
                "成交额": float(fields[6]),
                "振幅": float(fields[7]),
                "涨跌幅": float(fields[8]),
                "涨跌额": float(fields[9]),
                "换手率": float(fields[10]),
            })

    df = pd.DataFrame(records)
    logger.info(f"获取到 {symbol} 的 {len(df)} 条K线数据")
    return df


# ============ AKShare封装（带容错） ============

@retry_call
def fetch_industry_boards():
    """获取行业板块 - 东方财富 -> 新浪 -> AKShare"""
    try:
        return fetch_industry_boards_em()
    except Exception as e1:
        logger.warning(f"东方财富API失败: {e1}")
        try:
            return fetch_industry_boards_sina()
        except Exception as e2:
            logger.warning(f"新浪API失败: {e2}")
            import akshare as ak
            return ak.stock_board_industry_spot_em()


@retry_call
def fetch_concept_boards():
    """获取概念板块 - 东方财富 -> AKShare"""
    try:
        return fetch_concept_boards_em()
    except Exception as e1:
        logger.warning(f"东方财富API失败: {e1}")
        try:
            import akshare as ak
            return ak.stock_board_concept_spot_em()
        except Exception as e2:
            logger.warning(f"AKShare失败: {e2}")
            # 新浪没有概念板块接口，返回空
            return pd.DataFrame(columns=["板块代码", "板块名称", "最新价", "涨跌幅"])


@retry_call
def fetch_fund_flow(board_type="industry"):
    """获取资金流向 - 东方财富 -> AKShare"""
    try:
        if board_type == "concept":
            return fetch_concept_fund_flow_em()
        return fetch_fund_flow_em()
    except Exception as e1:
        logger.warning(f"东方财富资金流向API失败: {e1}")
        try:
            import akshare as ak
            if board_type == "concept":
                df = ak.stock_fund_flow_concept()
            else:
                df = ak.stock_fund_flow_industry()
            # 标准化列名
            col_map = {
                "行业": "板块名称", "行业指数": "行业指数",
                "行业-涨跌幅": "涨跌幅", "流入资金": "流入资金",
                "流出资金": "流出资金", "净额": "主力净流入",
                "公司家数": "公司家数", "领涨股": "领涨股",
                "领涨股-涨跌幅": "领涨股涨跌幅", "当前价": "领涨股当前价",
            }
            df = df.rename(columns=col_map)
            # 生成板块代码（用行业名称）
            df["板块代码"] = df["板块名称"]
            return df
        except Exception as e2:
            logger.warning(f"AKShare资金流向失败: {e2}")
            raise


@retry_call
def fetch_board_kline(symbol: str, period: str = "日k",
                      start_date: str = "20240101",
                      end_date: str = "20261231") -> pd.DataFrame:
    """获取板块K线 - 东方财富 -> AKShare"""
    period_map = {"日k": "101", "周k": "102", "月k": "103"}
    em_period = period_map.get(period, "101")
    try:
        return fetch_board_kline_em(symbol, em_period, start_date, end_date)
    except Exception as e1:
        logger.warning(f"东方财富K线API失败: {e1}")
        try:
            import akshare as ak
            return ak.stock_board_industry_hist_em(
                symbol=symbol, period=period,
                start_date=start_date, end_date=end_date, adjust=""
            )
        except Exception as e2:
            logger.warning(f"AKShare K线失败: {e2}")
            raise


def fetch_all_boards():
    """获取所有板块（行业+概念）"""
    industry = fetch_industry_boards()
    concept = fetch_concept_boards()
    return industry, concept
