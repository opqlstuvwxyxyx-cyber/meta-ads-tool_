"""環境変数（.env）から Meta API の認証情報を読み込む"""

import os
from dotenv import load_dotenv

load_dotenv()

META_APP_ID: str = os.environ.get("META_APP_ID", "")
META_APP_SECRET: str = os.environ.get("META_APP_SECRET", "")
META_ACCESS_TOKEN: str = os.environ.get("META_ACCESS_TOKEN", "")


def validate_config() -> None:
    """認証情報が揃っているか確認する。不足があれば ValueError を投げる。"""
    missing = [
        name
        for name, val in [
            ("META_APP_ID", META_APP_ID),
            ("META_APP_SECRET", META_APP_SECRET),
            ("META_ACCESS_TOKEN", META_ACCESS_TOKEN),
        ]
        if not val
    ]
    if missing:
        raise ValueError(
            f"以下の環境変数が .env に設定されていません: {', '.join(missing)}"
        )
