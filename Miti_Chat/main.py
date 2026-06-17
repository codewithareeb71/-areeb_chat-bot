#!/usr/bin/env python3
"""
Miti_Chat AI - Professional AI Chatbot powered by Ollama and Llama 3
Built with Python and PyQt6
"""

import sys
import os
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

log_filename = datetime.now().strftime("miti_chat_%Y%m%d.log")
log_path = os.path.join(LOG_DIR, log_filename)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(log_path, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)


def main():
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QFont, QIcon

    app = QApplication(sys.argv)
    app.setApplicationName("Miti_Chat AI")
    app.setApplicationVersion("1.0.0")

    font = QFont("Segoe UI", 10)
    app.setFont(font)

    from database.database import init_database, verify_database

    try:
        init_database()
        if not verify_database():
            logger.error("Database verification failed")
            QMessageBox.critical(
                None, "Database Error", "Failed to initialize database. Please check permissions."
            )
            return 1
        logger.info("Database initialized and verified successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        QMessageBox.critical(
            None, "Database Error", f"Failed to initialize database: {str(e)}"
        )
        return 1

    from ui.main_window import MainWindow

    window = MainWindow()
    window.show()

    exit_code = app.exec()

    from database.database import backup_database
    try:
        backup_database()
        logger.info("Backup completed on exit")
    except Exception as e:
        logger.warning(f"Backup on exit failed: {e}")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
