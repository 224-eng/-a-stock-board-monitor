"""交易时段工具"""
from datetime import datetime, time


def is_trading_time() -> bool:
    """判断当前是否为A股交易时段"""
    now = datetime.now()
    weekday = now.weekday()
    if weekday >= 5:  # 周末
        return False
    current = now.time()
    morning = time(9, 30) <= current <= time(11, 30)
    afternoon = time(13, 0) <= current <= time(15, 0)
    return morning or afternoon


def is_trading_day() -> bool:
    """判断今天是否为交易日（不含节假日判断）"""
    return datetime.now().weekday() < 5


def market_status() -> str:
    """返回市场状态描述"""
    now = datetime.now()
    weekday = now.weekday()
    if weekday >= 5:
        return "休市（周末）"
    current = now.time()
    if current < time(9, 30):
        return "盘前"
    elif current <= time(11, 30):
        return "交易中（上午）"
    elif current < time(13, 0):
        return "午休"
    elif current <= time(15, 0):
        return "交易中（下午）"
    else:
        return "已收盘"
