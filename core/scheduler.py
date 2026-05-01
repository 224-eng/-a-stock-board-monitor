"""定时任务管理"""
from apscheduler.schedulers.background import BackgroundScheduler
from config.settings import SCHEDULE_HOUR, SCHEDULE_MINUTE
from utils.logger import logger


def create_scheduler():
    """创建并配置后台调度器"""
    scheduler = BackgroundScheduler()

    # 延迟导入避免循环依赖
    def scheduled_update():
        from scripts.update_data import main
        try:
            logger.info("定时任务触发：开始数据更新")
            main()
        except Exception as e:
            logger.error(f"定时任务执行失败: {e}")

    # 每日收盘后更新
    scheduler.add_job(
        scheduled_update,
        "cron",
        hour=SCHEDULE_HOUR,
        minute=SCHEDULE_MINUTE,
        day_of_week="mon-fri",  # 仅工作日
        id="daily_update",
        name="每日数据更新",
        replace_existing=True,
    )

    logger.info(f"定时任务已配置：每个工作日 {SCHEDULE_HOUR}:{SCHEDULE_MINUTE:02d} 执行")
    return scheduler
