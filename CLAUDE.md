# Meta広告 自動入稿ツール（MVP）

## プロジェクト概要

CSVファイルから1行読み込んで、Meta広告マネージャに広告を1本作成するCLIツール。
社内数名で利用するMVP（最小機能版）。GUIは後日追加予定。

## 技術スタック

- Python 3.10+
- facebook-business SDK（Meta公式）
- pandas（CSV読み込み）
- python-dotenv（認証情報管理）

GUIライブラリは**使わない**（CLIで十分）。

## ディレクトリ構成

```
meta-ads-tool/
├── .env                  # 認証情報（gitignore対象）
├── .env.example          # サンプル
├── .gitignore
├── requirements.txt
├── README.md
├── CLAUDE.md             # このファイル
├── main.py               # エントリーポイント
├── config.py             # 環境変数読み込み
├── meta_client.py        # Meta API呼び出し
├── csv_loader.py         # CSV読み込み + バリデーション
├── sample_input.csv      # 動作確認用サンプル
└── creatives/            # クリエイティブファイル置き場
    └── (画像/動画)
```

## CSVのカラム仕様

| カラム名 | 型 | 例 | 必須 |
|---|---|---|---|
| ad_account_id | str | act_123456789 | ✅ |
| campaign_name | str | 2026春_新商品_CV | ✅ |
| campaign_objective | str | OUTCOME_SALES | ✅ |
| adset_name | str | 20-40代_東京 | ✅ |
| daily_budget_jpy | int | 3000 | ✅ |
| start_time | str (ISO8601) | 2026-05-10T09:00:00+09:00 | ✅ |
| age_min | int | 20 | ✅ |
| age_max | int | 40 | ✅ |
| gender | str | all/male/female | ✅ |
| country | str | JP | ✅ |
| page_id | str | 123456789 | ✅ |
| ad_name | str | クリエイティブA | ✅ |
| creative_path | str | creatives/img.jpg | ✅ |
| primary_text | str | この春の新商品... | ✅ |
| headline | str | 今だけ50%OFF | ✅ |
| link_url | str | https://example.com | ✅ |

## 動作仕様

```bash
# ドライラン（バリデーションのみ、APIは呼ばない）
python main.py --csv sample_input.csv --dry-run

# 本番入稿（必ずPAUSED状態で作成される）
python main.py --csv sample_input.csv

# 行を指定して入稿
python main.py --csv sample_input.csv --row 0
```

## 重要な制約

1. **必ずPAUSED状態で作成**（status='PAUSED'をハードコード）。誤配信防止。
2. **special_ad_categories は []**（空配列）でOK
3. **日予算は円単位の整数**でCSVに記載。Meta APIには「JPYの場合は円のまま整数」で渡す（USDのようなセント変換は不要）
4. クリエイティブは画像（jpg/png）と動画（mp4/mov）に対応
5. 動画の場合はサムネイルとして1x1のダミーPNGをアップロードして hash を取得（参考実装あり）

## 環境変数（.env）

```
META_APP_ID=xxxxxxxxxxxxx
META_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxx
META_ACCESS_TOKEN=EAAxxxxxxxxxxx...
```

## 実装順序

1. requirements.txt + .env.example + .gitignore + README.md
2. config.py（環境変数読み込み）
3. csv_loader.py（CSV読み込み + バリデーション）
4. sample_input.csv（テスト用ダミーデータ）
5. main.py の `--dry-run` モード（API呼ばずに検証だけ）
6. meta_client.py（Meta API呼び出し）
7. main.py の本番モード
8. README.md に使い方を追記

## エラーハンドリング方針

- バリデーションエラー: どのカラムが何の理由でNGか、行番号付きで明示
- API エラー: facebook_business.exceptions.FacebookRequestError をキャッチして、エラーコードとメッセージを表示
- 途中で失敗した場合: すでに作成済みのオブジェクト（Campaign等）のIDをログに残す（手動でロールバックできるように）
