"""初始化数据库"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.db_manager import init_db

if __name__ == "__main__":
    init_db()
    print("数据库初始化完成！")
