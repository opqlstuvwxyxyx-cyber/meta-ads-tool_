"""Meta広告 自動入稿ツール エントリーポイント"""

from __future__ import annotations

import argparse
import getpass
import logging
import sys

from csv_loader import load_csv
from log_setup import setup_logging

log = logging.getLogger("meta_ads")

_SEP = "=" * 60


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Meta広告 自動入稿ツール（MVP）")
    parser.add_argument("--csv", required=True, metavar="FILE", help="入稿データの CSV ファイルパス")
    parser.add_argument("--dry-run", action="store_true", help="バリデーションのみ実行（API は呼ばない）")
    parser.add_argument(
        "--row", type=int, default=None, metavar="N",
        help="入稿する行番号（0-indexed）。省略すると全行を処理",
    )
    return parser.parse_args()


def _print_row(row: dict, index: int) -> None:
    print(f"\n--- 行 {index} ---")
    for key, value in row.items():
        print(f"  {key}: {value}")


# ---------------------------------------------------------------------------
# dry-run
# ---------------------------------------------------------------------------

def run_dry_run(csv_path: str, row_index: int | None) -> None:
    print(f"[dry-run] CSVを読み込み中: {csv_path}")
    log.info(f"[dry-run] 開始: csv={csv_path}, row={row_index}")

    rows = load_csv(csv_path, row_index=row_index)
    print(f"[dry-run] バリデーション OK。処理対象: {len(rows)} 行")
    log.info(f"[dry-run] バリデーション OK。処理対象: {len(rows)} 行")

    for i, row in enumerate(rows):
        actual_index = row_index if row_index is not None else i
        _print_row(row, actual_index)
        log.info(f"[dry-run] 行 {actual_index}: {row}")

    print("\n[dry-run] 完了。API への送信はありませんでした。")
    log.info("[dry-run] 完了")


# ---------------------------------------------------------------------------
# 本番入稿
# ---------------------------------------------------------------------------

def run_submit(csv_path: str, row_index: int | None) -> list[dict]:
    """
    CSV を読み込んで入稿する。
    1行失敗しても残りを継続し、全行の結果リストを返す。
    """
    from config import validate_config
    from facebook_business.exceptions import FacebookRequestError
    import meta_client

    validate_config()
    meta_client.init_api()

    print(f"CSVを読み込み中: {csv_path}")
    log.info(f"入稿開始: user={getpass.getuser()}, csv={csv_path}, row={row_index}")

    rows = load_csv(csv_path, row_index=row_index)
    print(f"処理対象: {len(rows)} 行\n")
    log.info(f"処理対象: {len(rows)} 行")

    results: list[dict] = []

    for i, row in enumerate(rows):
        actual_index = row_index if row_index is not None else i
        print(f"=== 行 {actual_index} / {row['ad_name']} ===")
        log.info(f"--- 行 {actual_index} 開始: ad_name={row['ad_name']}, account={row['ad_account_id']} ---")

        result: dict = {
            "row_index": actual_index,
            "ad_name": row["ad_name"],
            "success": False,
            "error_code": None,
            "error_message": None,
            "campaign_id": None,
            "adset_id": None,
        }

        try:
            # Step 1: クリエイティブのアップロード
            print("クリエイティブをアップロード中...")
            object_id, object_type, thumbnail_hash = meta_client.upload_creative(
                row["creative_path"], row["ad_account_id"]
            )
            log.info(f"  クリエイティブアップロード完了: type={object_type}, id={object_id}")

            # Step 2: キャンペーン作成
            print("キャンペーンを作成中...")
            campaign_id = meta_client.create_campaign(
                name=row["campaign_name"],
                objective=row["campaign_objective"],
                account_id=row["ad_account_id"],
            )
            result["campaign_id"] = campaign_id
            print(f"  ✅ Campaign 作成完了 (id={campaign_id})")
            log.info(f"  Campaign 作成完了: id={campaign_id}")

            # Step 3: 広告セット作成
            print("広告セットを作成中...")
            adset_id = meta_client.create_adset(
                name=row["adset_name"],
                campaign_id=campaign_id,
                daily_budget_jpy=row["daily_budget_jpy"],
                start_time=row["start_time"],
                age_min=row["age_min"],
                age_max=row["age_max"],
                gender=row["gender"],
                country=row["country"],
                account_id=row["ad_account_id"],
                objective=row["campaign_objective"],
            )
            result["adset_id"] = adset_id
            print(f"  ✅ AdSet 作成完了 (id={adset_id})")
            log.info(f"  AdSet 作成完了: id={adset_id}")

            # Step 4: AdCreative 作成
            print("AdCreative を作成中...")
            creative_id = meta_client.create_ad_creative(
                name=row["ad_name"],
                page_id=row["page_id"],
                object_id=object_id,
                object_type=object_type,
                primary_text=row["primary_text"],
                headline=row["headline"],
                link_url=row["link_url"],
                thumbnail_hash=thumbnail_hash,
                account_id=row["ad_account_id"],
            )
            print(f"  ✅ AdCreative 作成完了 (id={creative_id})")
            log.info(f"  AdCreative 作成完了: id={creative_id}")

            # Step 5: Ad 作成
            print("広告を作成中...")
            ad_id = meta_client.create_ad(
                name=row["ad_name"],
                adset_id=adset_id,
                creative_id=creative_id,
                account_id=row["ad_account_id"],
            )
            print(f"  ✅ Ad 作成完了 (id={ad_id})")
            log.info(f"  Ad 作成完了: id={ad_id}")

            result["success"] = True
            print(
                f"\n✅ 入稿完了: Campaign={campaign_id} | AdSet={adset_id}"
                f" | Creative={creative_id} | Ad={ad_id}\n"
            )
            log.info(
                f"行 {actual_index} 入稿完了: Campaign={campaign_id},"
                f" AdSet={adset_id}, Creative={creative_id}, Ad={ad_id}"
            )

        except FacebookRequestError as e:
            result["error_code"] = e.api_error_code()
            result["error_message"] = e.api_error_message()
            print(f"\n❌ Meta API エラー (行 {actual_index}):", file=sys.stderr)
            print(f"   エラーコード : {e.api_error_code()}", file=sys.stderr)
            print(f"   メッセージ   : {e.api_error_message()}", file=sys.stderr)
            log.error(
                f"行 {actual_index} API エラー: code={e.api_error_code()},"
                f" message={e.api_error_message()}"
            )
            if result["campaign_id"]:
                print(f"   [要ロールバック] Campaign ID : {result['campaign_id']}", file=sys.stderr)
                log.error(f"  要ロールバック - Campaign ID: {result['campaign_id']}")
            if result["adset_id"]:
                print(f"   [要ロールバック] AdSet ID    : {result['adset_id']}", file=sys.stderr)
                log.error(f"  要ロールバック - AdSet ID: {result['adset_id']}")
            print()

        results.append(result)

    return results


# ---------------------------------------------------------------------------
# サマリ表示
# ---------------------------------------------------------------------------

def _format_summary(results: list[dict]) -> str:
    total = len(results)
    success_count = sum(1 for r in results if r["success"])
    fail_count = total - success_count
    failures = [r for r in results if not r["success"]]

    lines = [
        _SEP,
        " 入稿サマリ",
        _SEP,
        f" 合計: {total} 行",
        f" 成功: {success_count} 行",
        f" 失敗: {fail_count} 行",
    ]

    if failures:
        lines.append("")
        lines.append(" [失敗した行]")
        for r in failures:
            lines.append(
                f"   行 {r['row_index']} (ad_name={r['ad_name']}):"
                f" エラーコード {r['error_code']} - {r['error_message']}"
            )
            rollbacks = []
            if r["campaign_id"]:
                rollbacks.append(f"Campaign={r['campaign_id']}")
            if r["adset_id"]:
                rollbacks.append(f"AdSet={r['adset_id']}")
            if rollbacks:
                lines.append(f"     要ロールバック: {', '.join(rollbacks)}")

    lines.append(_SEP)
    return "\n".join(lines)


def _print_summary(results: list[dict]) -> None:
    summary = _format_summary(results)
    print(summary)
    log.info("サマリ:\n" + summary)


# ---------------------------------------------------------------------------
# エントリーポイント
# ---------------------------------------------------------------------------

def main() -> None:
    args = parse_args()
    _, log_path = setup_logging()
    print(f"ログファイル: {log_path}")

    try:
        if args.dry_run:
            run_dry_run(args.csv, args.row)
        else:
            results = run_submit(args.csv, args.row)
            _print_summary(results)
            if any(not r["success"] for r in results):
                sys.exit(1)
    except (FileNotFoundError, ValueError) as e:
        print(f"エラー: {e}", file=sys.stderr)
        log.error(f"エラー: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
