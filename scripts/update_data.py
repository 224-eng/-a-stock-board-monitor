"""独立数据更新脚本 - 可被Windows任务计划程序调用"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime, timedelta
from core.data_fetcher import fetch_industry_boards, fetch_concept_boards, fetch_fund_flow, fetch_board_kline
from core.db_manager import (
    init_db, save_boards, save_kline, save_fund_flow,
    get_boards, get_latest_kline_date, log_update,
)
from utils.logger import logger


def update_boards():
    """更新板块列表"""
    try:
        industry = fetch_industry_boards()
        save_boards(industry, "industry")

        concept = fetch_concept_boards()
        save_boards(concept, "concept")

        log_update("update_boards", "success", f"行业{len(industry)}个，概念{len(concept)}个")
    except Exception as e:
        logger.error(f"更新板块列表失败: {e}")
        log_update("update_boards", "failed", str(e))


def update_kline():
    """增量更新K线数据"""
    boards = get_boards()
    if boards.empty:
        logger.warning("板块列表为空，跳过K线更新")
        return

    success_count = 0
    fail_count = 0
    end_date = datetime.now().strftime("%Y%m%d")

    for _, row in boards.iterrows():
        code = row["board_code"]
        name = row["board_name"]

        # 增量更新：从最新日期的下一天开始
        latest_date = get_latest_kline_date(code)
        if latest_date:
            start_date = (datetime.strptime(latest_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y%m%d")
        else:
            # 首次拉取近一年数据
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

        if start_date >= end_date:
            continue  # 已是最新

        try:
            df = fetch_board_kline(name, "日k", start_date, end_date)
            if not df.empty:
                save_kline(df, code)
                success_count += 1
        except Exception as e:
            logger.error(f"更新 {name} K线失败: {e}")
            fail_count += 1

    log_update("update_kline", "success", f"成功{success_count}个，失败{fail_count}个")


def update_fund_flow():
    """更新资金流向"""
    try:
        df = fetch_fund_flow()
        if not df.empty:
            save_fund_flow(df)
        log_update("update_fund_flow", "success", f"{len(df)}条数据")
    except Exception as e:
        logger.error(f"更新资金流向失败: {e}")
        log_update("update_fund_flow", "failed", str(e))


def main():
    """执行全部更新任务"""
    logger.info("=" * 50)
    logger.info(f"开始数据更新任务 - {datetime.now()}")
    logger.info("=" * 50)

    init_db()

    update_boards()
    update_kline()
    update_fund_flow()

    logger.info("数据更新任务完成")


if __name__ == "__main__":
    main()
