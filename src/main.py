"""Composition Root -- single entry point for the application."""

from src.gui.main_window import MainWindow
from src.storage.db_connection import get_connection
from src.storage.db_initializer import initialize_database


def main() -> None:
    """初始化数据库并启动 GUI 主窗口。"""
    # 初始化 SQLite 数据库（幂等操作，首次运行自动建表）
    conn = get_connection()
    initialize_database(conn)

    # 启动 GUI
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()
