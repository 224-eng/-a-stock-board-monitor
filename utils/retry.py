"""重试装饰器"""
import time
import random
from functools import wraps
from config.settings import API_CALL_DELAY_MIN, API_CALL_DELAY_MAX, API_MAX_RETRIES
from utils.logger import logger


def retry_call(func=None, *, max_retries=None, delay_min=None, delay_max=None):
    """带重试和限速的装饰器，用于AKShare等网络调用"""
    if max_retries is None:
        max_retries = API_MAX_RETRIES
    if delay_min is None:
        delay_min = API_CALL_DELAY_MIN
    if delay_max is None:
        delay_max = API_CALL_DELAY_MAX

    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    # 随机延时防反爬
                    time.sleep(random.uniform(delay_min, delay_max))
                    return f(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        logger.error(f"调用 {f.__name__} 失败（已重试{max_retries}次）: {e}")
                        raise
                    wait = delay_max * (attempt + 1)
                    logger.warning(f"调用 {f.__name__} 失败，{wait}秒后重试: {e}")
                    time.sleep(wait)
            return None
        return wrapper

    if func is not None:
        return decorator(func)
    return decorator
