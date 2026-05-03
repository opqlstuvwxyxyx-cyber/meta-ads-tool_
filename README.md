# Meta広告 自動入稿ツール（MVP）

CSVから読み込んでMeta広告を入稿する社内向けCLIツール。
作成された広告は **必ず PAUSED（停止状態）** で作成されます。

## セットアップ（初回のみ）

```bash
# 1. 依存ライブラリをインストール
pip install -r requirements.txt

# 2. 認証情報を設定
cp .env.example .env
# .env を開いて3つの値を入力する（下記「認証情報の取得」参照）
```

### 認証情報の取得

[Meta for Developers](https://developers.facebook.com/) でアプリを作成し、以下を `.env` に記入します。

| 変数名 | 取得場所 |
|---|---|
| `META_APP_ID` | アプリダッシュボード → 設定 → 基本 |
| `META_APP_SECRET` | 同上 |
| `META_ACCESS_TOKEN` | Graph API エクスプローラー または System User Token |

> **注意**: アクセストークンには `ads_management` 権限が必要です。

## 使い方

### 1. ドライラン（バリデーション確認）

APIは呼ばず、CSVの内容とバリデーション結果だけ確認できます。
**本番入稿前に必ず実行してください。**

```bash
python3 main.py --csv sample_input.csv --dry-run
```

### 2. 本番入稿（全行）

```bash
python3 main.py --csv sample_input.csv
```

### 3. 特定行だけ入稿（0-indexed）

```bash
python3 main.py --csv sample_input.csv --row 0
```

### 実行例

```
CSVを読み込み中: sample_input.csv
処理対象: 1 行

=== 行 0 / テスト広告_クリエイティブA ===
クリエイティブをアップロード中...
  画像アップロード完了 (hash=abc123...)
キャンペーンを作成中...
  ✅ Campaign 作成完了 (id=12345678)
広告セットを作成中...
  ✅ AdSet 作成完了 (id=87654321)
AdCreative を作成中...
  ✅ AdCreative 作成完了 (id=11223344)
広告を作成中...
  ✅ Ad 作成完了 (id=44332211)

✅ 入稿完了: Campaign=12345678 | AdSet=87654321 | Creative=11223344 | Ad=44332211
```

## CSVの書き方

`sample_input.csv` を参考に、1行1広告で記述します。

| カラム名 | 例 | 備考 |
|---|---|---|
| `ad_account_id` | `act_123456789` | `act_` 始まり必須 |
| `campaign_name` | `2026春_新商品_CV` | |
| `campaign_objective` | `OUTCOME_SALES` | [対応する目標](#対応するキャンペーン目標) 参照 |
| `adset_name` | `20-40代_東京` | |
| `daily_budget_jpy` | `3000` | 円単位の整数 |
| `start_time` | `2026-05-10T09:00:00+09:00` | ISO 8601 形式 |
| `age_min` | `20` | |
| `age_max` | `40` | |
| `gender` | `all` | `all` / `male` / `female` |
| `country` | `JP` | ISO 3166-1 alpha-2 |
| `page_id` | `123456789` | Facebook ページ ID |
| `ad_name` | `クリエイティブA` | |
| `creative_path` | `creatives/img.jpg` | jpg/png/mp4/mov に対応 |
| `primary_text` | `この春の新商品...` | |
| `headline` | `今だけ50%OFF` | |
| `link_url` | `https://example.com` | |

### 対応するキャンペーン目標

| `campaign_objective` | 最適化目標 |
|---|---|
| `OUTCOME_TRAFFIC` | LINK_CLICKS |
| `OUTCOME_SALES` | OFFSITE_CONVERSIONS |
| `OUTCOME_AWARENESS` | REACH |
| `OUTCOME_ENGAGEMENT` | POST_ENGAGEMENT |
| `OUTCOME_LEADS` | LEAD_GENERATION |
| `OUTCOME_APP_PROMOTION` | APP_INSTALLS |

## ログファイル

実行のたびに `logs/submit_YYYYMMDD_HHMMSS.log` が自動生成されます。

```
logs/
  submit_20260502_103000.log   ← 1回目の実行
  submit_20260502_114500.log   ← 2回目の実行
```

ログには以下が記録されます：

- 実行開始時刻・実行ユーザー・CSV パス
- 各行の処理開始・終了、作成した Campaign / AdSet / Creative / Ad の ID
- エラー内容（発生した場合）
- 最後の入稿サマリ（成功/失敗件数）

> `logs/` ディレクトリと `.log` ファイルは `.gitignore` で除外されています。

## エラーが出たとき

### API エラー（FacebookRequestError）

```
❌ Meta API エラー (行 0):
   エラーコード : 100
   メッセージ   : Invalid parameter
   [要ロールバック] Campaign ID : 12345678
```

`[要ロールバック]` に表示された ID を広告マネージャで手動削除してください。

### よくあるエラー

| 状況 | 対処 |
|---|---|
| `環境変数が .env に設定されていません` | `.env` を確認して3つの値を入力 |
| `CSVに必須カラムが不足しています` | ヘッダー行のカラム名をスペルミス含めて確認 |
| `ad_account_id は act_ で始まる必要があります` | `act_` を付け忘れていないか確認 |
| `--row N は範囲外です` | `--row` に指定した数字がCSVの行数未満か確認 |

## 注意事項

- 作成された広告は **必ず PAUSED（停止状態）** です。配信開始は広告マネージャから手動で行ってください。
- 認証情報（`.env`）は絶対に git にコミットしないでください（`.gitignore` で除外済み）。
- クリエイティブファイルは `creatives/` フォルダに置くと管理しやすいです。
