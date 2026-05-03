"""CSVファイルを読み込み、バリデーションして行ごとの dict のリストを返す"""

from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS: list[str] = [
    "ad_account_id",
    "campaign_name",
    "campaign_objective",
    "adset_name",
    "daily_budget_jpy",
    "start_time",
    "age_min",
    "age_max",
    "gender",
    "country",
    "page_id",
    "ad_name",
    "creative_path",
    "primary_text",
    "headline",
    "link_url",
]

VALID_GENDERS = {"all", "male", "female"}


def load_csv(path: str, row_index: int | None = None) -> list[dict]:
    """
    CSVを読み込んでバリデーションし、行ごとの dict のリストを返す。

    Args:
        path: CSV ファイルパス
        row_index: 指定した場合、その行だけ返す（0-indexed）

    Returns:
        各行を dict にしたリスト

    Raises:
        FileNotFoundError: ファイルが存在しない
        ValueError: カラム不足やデータ不正
    """
    try:
        df = pd.read_csv(path, dtype=str)
    except FileNotFoundError:
        raise FileNotFoundError(f"CSVファイルが見つかりません: {path}")

    _validate_columns(df)
    _validate_rows(df)

    if row_index is not None:
        if row_index < 0 or row_index >= len(df):
            raise ValueError(
                f"--row {row_index} は範囲外です（データ行数: {len(df)}）"
            )
        df = df.iloc[[row_index]]

    rows = _to_typed_dicts(df)
    return rows


def _validate_columns(df: pd.DataFrame) -> None:
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"CSVに必須カラムが不足しています: {missing}")


def _validate_rows(df: pd.DataFrame) -> None:
    errors: list[str] = []

    for i, row in df.iterrows():
        row_label = f"行 {i}"

        # 空値チェック
        for col in REQUIRED_COLUMNS:
            if pd.isna(row[col]) or str(row[col]).strip() == "":
                errors.append(f"{row_label}: '{col}' が空です")

        # 整数チェック
        for col in ("daily_budget_jpy", "age_min", "age_max"):
            try:
                val = int(row[col])
                if val <= 0:
                    errors.append(f"{row_label}: '{col}' は正の整数である必要があります（値: {row[col]}）")
            except (ValueError, TypeError):
                errors.append(f"{row_label}: '{col}' は整数である必要があります（値: {row[col]}）")

        # gender チェック
        gender = str(row["gender"]).strip().lower()
        if gender not in VALID_GENDERS:
            errors.append(
                f"{row_label}: 'gender' は {VALID_GENDERS} のいずれかである必要があります（値: {row['gender']}）"
            )

        # ad_account_id のフォーマットチェック
        if not str(row["ad_account_id"]).startswith("act_"):
            errors.append(
                f"{row_label}: 'ad_account_id' は 'act_' で始まる必要があります（値: {row['ad_account_id']}）"
            )

        # link_url のフォーマットチェック
        url = str(row["link_url"]).strip()
        if not (url.startswith("http://") or url.startswith("https://")):
            errors.append(
                f"{row_label}: 'link_url' は http:// または https:// で始まる必要があります（値: {url}）"
            )

    if errors:
        error_text = "\n".join(errors)
        raise ValueError(f"バリデーションエラー:\n{error_text}")


def _to_typed_dicts(df: pd.DataFrame) -> list[dict]:
    """pandas の文字列型カラムを適切な Python 型に変換して dict のリストにする"""
    rows = []
    for _, row in df.iterrows():
        rows.append({
            "ad_account_id": str(row["ad_account_id"]).strip(),
            "campaign_name": str(row["campaign_name"]).strip(),
            "campaign_objective": str(row["campaign_objective"]).strip(),
            "adset_name": str(row["adset_name"]).strip(),
            "daily_budget_jpy": int(row["daily_budget_jpy"]),
            "start_time": str(row["start_time"]).strip(),
            "age_min": int(row["age_min"]),
            "age_max": int(row["age_max"]),
            "gender": str(row["gender"]).strip().lower(),
            "country": str(row["country"]).strip(),
            "page_id": str(row["page_id"]).strip(),
            "ad_name": str(row["ad_name"]).strip(),
            "creative_path": str(row["creative_path"]).strip(),
            "primary_text": str(row["primary_text"]).strip(),
            "headline": str(row["headline"]).strip(),
            "link_url": str(row["link_url"]).strip(),
        })
    return rows
