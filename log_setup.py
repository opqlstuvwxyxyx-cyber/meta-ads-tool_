"""ログファイルのセットアップ"""

from __future__ import annotations

import logging
import os
from datetime import datetime


def setup_logging() -> tuple[logging.Logger, str]:
    """
    logs/ ディレクトリにタイムスタンプ付きログファイルを作成する。
    コンソール出力は print で維持するため FileHandler のみ追加する。

    Returns:
        (logger, log_file_path)
    """
    os.makedirs("logs", exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = f"logs/submit_{timestamp}.log"

    logger = logging.getLogger("meta_ads")
    logger.setLevel(logging.INFO)

    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setLevel(logging.INFO)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(handler)

    return logger, log_path
