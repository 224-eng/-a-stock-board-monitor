"""全局配置"""
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 数据库路径
DB_PATH = PROJECT_ROOT / "data" / "stock_monitor.db"

# 日志配置
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

# AKShare 调用配置
API_CALL_DELAY_MIN = 1.0  # 最小延时（秒）
API_CALL_DELAY_MAX = 3.0  # 最大延时（秒）
API_MAX_RETRIES = 3       # 最大重试次数

# K线数据默认拉取天数（首次初始化）
DEFAULT_KLINE_DAYS = 365

# 定时任务配置
SCHEDULE_HOUR = 16
SCHEDULE_MINUTE = 10
