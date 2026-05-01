"""数据库管理模块"""
import sqlite3
import pandas as pd
from pathlib import Path
from config.settings import DB_PATH
from utils.logger import logger


def get_connection():
    """获取数据库连接"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """初始化数据库表结构"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS boards (
            board_code TEXT PRIMARY KEY,
            board_name TEXT NOT NULL,
            board_type TEXT NOT NULL,
            latest_price REAL,
            change_pct REAL,
            total_mv REAL,
            turnover_rate REAL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS board_kline (
            board_code TEXT,
            trade_date TEXT,
            open REAL,
            close REAL,
            high REAL,
            low REAL,
            volume REAL,
            amount REAL,
            amplitude REAL,
            change_pct REAL,
            turnover_rate REAL,
            PRIMARY KEY (board_code, trade_date)
        );

        CREATE TABLE IF NOT EXISTS fund_flow (
            board_code TEXT,
            trade_date TEXT,
            main_net_inflow REAL,
            main_net_pct REAL,
            super_large_net REAL,
            large_net REAL,
            medium_net REAL,
            small_net REAL,
            change_pct REAL,
            PRIMARY KEY (board_code, trade_date)
        );

        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            board_code TEXT,
            title TEXT NOT NULL,
            content TEXT,
            source TEXT,
            publish_time TIMESTAMP,
            url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS update_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_name TEXT,
            status TEXT,
            message TEXT,
            run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_kline_code ON board_kline(board_code);
        CREATE INDEX IF NOT EXISTS idx_kline_date ON board_kline(trade_date);
        CREATE INDEX IF NOT EXISTS idx_fund_code ON fund_flow(board_code);
        CREATE INDEX IF NOT EXISTS idx_fund_date ON fund_flow(trade_date);
        CREATE INDEX IF NOT EXISTS idx_news_board ON news(board_code);
    """)

    conn.commit()
    conn.close()
    logger.info("数据库初始化完成")


def _to_float(val):
    """安全转换为浮点数"""
    try:
        if val is None or val == "-":
            return 0.0
        return float(val)
    except (ValueError, TypeError):
        return 0.0


def save_boards(df: pd.DataFrame, board_type: str):
    """保存板块数据（全量更新）"""
    conn = get_connection()
    now = pd.Timestamp.now().isoformat()

    records = []
    for _, row in df.iterrows():
        records.append((
            str(row.get("板块代码", row.get("code", ""))),
            str(row.get("板块名称", row.get("name", ""))),
            board_type,
            _to_float(row.get("最新价", row.get("latest_price", 0))),
            _to_float(row.get("涨跌幅", row.get("change_pct", 0))),
            _to_float(row.get("总市值", row.get("total_mv", 0))),
            _to_float(row.get("换手率", row.get("turnover_rate", 0))),
            now,
        ))

    conn.executemany(
        """INSERT OR REPLACE INTO boards
           (board_code, board_name, board_type, latest_price, change_pct, total_mv, turnover_rate, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        records,
    )
    conn.commit()
    conn.close()
    logger.info(f"保存 {len(records)} 条 {board_type} 板块数据")


def save_kline(df: pd.DataFrame, board_code: str):
    """保存K线数据"""
    conn = get_connection()

    records = []
    for _, row in df.iterrows():
        records.append((
            board_code,
            str(row.get("日期", row.get("date", ""))),
            _to_float(row.get("开盘", row.get("open", 0))),
            _to_float(row.get("收盘", row.get("close", 0))),
            _to_float(row.get("最高", row.get("high", 0))),
            _to_float(row.get("最低", row.get("low", 0))),
            _to_float(row.get("成交量", row.get("volume", 0))),
            _to_float(row.get("成交额", row.get("amount", 0))),
            _to_float(row.get("振幅", row.get("amplitude", 0))),
            _to_float(row.get("涨跌幅", row.get("change_pct", 0))),
            _to_float(row.get("换手率", row.get("turnover_rate", 0))),
        ))

    conn.executemany(
        """INSERT OR REPLACE INTO board_kline
           (board_code, trade_date, open, close, high, low, volume, amount, amplitude, change_pct, turnover_rate)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        records,
    )
    conn.commit()
    conn.close()


def save_fund_flow(df: pd.DataFrame):
    """保存资金流向数据（兼容多种数据格式）"""
    conn = get_connection()
    today = pd.Timestamp.now().strftime("%Y-%m-%d")

    records = []
    for _, row in df.iterrows():
        # 板块代码：优先用板块代码，其次用板块名称
        code = str(row.get("板块代码", row.get("板块名称", row.get("code", ""))))
        date = str(row.get("日期", row.get("date", today)))

        # 主力净流入：尝试多种字段名
        main_inflow = _to_float(row.get("主力净流入",
            row.get("主力净流入-净额",
            row.get("净额",
            row.get("main_net_inflow", 0)))))

        main_pct = _to_float(row.get("主力净占比",
            row.get("主力净流入-净占比",
            row.get("main_net_pct", 0))))

        super_large = _to_float(row.get("超大单净流入",
            row.get("超大单净流入-净额",
            row.get("super_large_net", 0))))

        large = _to_float(row.get("大单净流入",
            row.get("大单净流入-净额",
            row.get("large_net", 0))))

        medium = _to_float(row.get("中单净流入",
            row.get("中单净流入-净额",
            row.get("medium_net", 0))))

        small = _to_float(row.get("小单净流入",
            row.get("小单净流入-净额",
            row.get("small_net", 0))))

        change_pct = _to_float(row.get("涨跌幅",
            row.get("行业-涨跌幅",
            row.get("change_pct", 0))))

        records.append((code, date, main_inflow, main_pct, super_large, large, medium, small, change_pct))

    conn.executemany(
        """INSERT OR REPLACE INTO fund_flow
           (board_code, trade_date, main_net_inflow, main_net_pct, super_large_net, large_net, medium_net, small_net, change_pct)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        records,
    )
    conn.commit()
    conn.close()
    logger.info(f"保存 {len(records)} 条资金流向数据")


def save_news(df: pd.DataFrame, board_code: str = None):
    """保存新闻数据"""
    conn = get_connection()

    records = []
    for _, row in df.iterrows():
        title = str(row.get("新闻标题", row.get("title", "")))
        if not title:
            continue
        records.append((
            board_code,
            title,
            str(row.get("新闻内容", row.get("content", ""))),
            str(row.get("文章来源", row.get("source", ""))),
            str(row.get("发布时间", row.get("publish_time", ""))),
            str(row.get("新闻链接", row.get("url", ""))),
        ))

    if records:
        conn.executemany(
            """INSERT OR IGNORE INTO news
               (board_code, title, content, source, publish_time, url)
               VALUES (?, ?, ?, ?, ?, ?)""",
            records,
        )
        conn.commit()
    conn.close()
    logger.info(f"保存 {len(records)} 条新闻数据")


def log_update(task_name: str, status: str, message: str = ""):
    """记录更新日志"""
    conn = get_connection()
    conn.execute(
        "INSERT INTO update_log (task_name, status, message) VALUES (?, ?, ?)",
        (task_name, status, message),
    )
    conn.commit()
    conn.close()


# ============ 查询函数 ============

def get_boards(board_type: str = None) -> pd.DataFrame:
    """获取板块列表"""
    conn = get_connection()
    if board_type:
        df = pd.read_sql("SELECT * FROM boards WHERE board_type = ? ORDER BY change_pct DESC", conn, params=(board_type,))
    else:
        df = pd.read_sql("SELECT * FROM boards ORDER BY board_type, change_pct DESC", conn)
    conn.close()
    return df


def get_kline(board_code: str, days: int = 365) -> pd.DataFrame:
    """获取K线数据"""
    conn = get_connection()
    df = pd.read_sql(
        "SELECT * FROM board_kline WHERE board_code = ? ORDER BY trade_date DESC LIMIT ?",
        conn, params=(board_code, days),
    )
    conn.close()
    if not df.empty:
        df = df.sort_values("trade_date").reset_index(drop=True)
    return df


def get_latest_kline_date(board_code: str) -> str:
    """获取板块最新K线日期"""
    conn = get_connection()
    cursor = conn.execute(
        "SELECT MAX(trade_date) FROM board_kline WHERE board_code = ?",
        (board_code,),
    )
    result = cursor.fetchone()
    conn.close()
    return result[0] if result and result[0] else None


def get_fund_flow(trade_date: str = None, limit: int = 100) -> pd.DataFrame:
    """获取资金流向数据"""
    conn = get_connection()
    if trade_date:
        df = pd.read_sql(
            "SELECT * FROM fund_flow WHERE trade_date = ? ORDER BY main_net_inflow DESC LIMIT ?",
            conn, params=(trade_date, limit),
        )
    else:
        # 获取最新日期
        cursor = conn.execute("SELECT MAX(trade_date) FROM fund_flow")
        latest = cursor.fetchone()[0]
        if latest:
            df = pd.read_sql(
                "SELECT * FROM fund_flow WHERE trade_date = ? ORDER BY main_net_inflow DESC LIMIT ?",
                conn, params=(latest, limit),
            )
        else:
            df = pd.DataFrame()
    conn.close()
    return df


def get_news(board_code: str = None, limit: int = 50) -> pd.DataFrame:
    """获取新闻数据"""
    conn = get_connection()
    if board_code:
        df = pd.read_sql(
            "SELECT * FROM news WHERE board_code = ? ORDER BY publish_time DESC LIMIT ?",
            conn, params=(board_code, limit),
        )
    else:
        df = pd.read_sql(
            "SELECT * FROM news ORDER BY publish_time DESC LIMIT ?",
            conn, params=(limit,),
        )
    conn.close()
    return df
