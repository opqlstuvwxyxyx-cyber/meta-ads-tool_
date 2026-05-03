# Claude Code への初期プロンプト

以下を Claude Code の最初のメッセージとしてそのまま貼り付けてください。

---

## プロンプト本文

```
こんにちは。このプロジェクトは Meta広告の自動入稿ツール（MVP）です。

まず CLAUDE.md を読んで、プロジェクトの全体像を把握してください。

そのうえで、CLAUDE.md の「実装順序」に従って、以下を順番に作ってください：

1. requirements.txt は既にあるので、足りない依存があれば追記してください
2. config.py を作成（python-dotenv で .env を読み、META_APP_ID/SECRET/TOKEN を export）
3. csv_loader.py を作成（pandas でCSVを読み、必須カラムのバリデーション、行ごとの dict のリストを返す）
4. main.py を作成（argparse で --csv と --dry-run と --row を受ける。--dry-run なら csv_loader だけ実行して内容を表示）
5. ここで一度動作確認します。`python main.py --csv sample_input.csv --dry-run` が動くか確認してください

次のステップ（Meta API 連携）は、上記が動いてから指示します。

【重要な制約】
- 広告は必ず status='PAUSED' で作成（CLAUDE.md 参照）
- special_ad_categories は []
- 日予算は円単位の整数のまま渡す（USDのようなセント変換不要）
- 認証情報は絶対にハードコードしない、必ず .env 経由

【コーディング規約】
- 日本語コメントOK
- print文で進捗を出してOK（CLIツールなので）
- 型ヒントは付けてください
- 例外はキャッチしすぎず、エラー内容が分かるように
```

---

## 上記が動いたら、続けて以下を投げる

```
動作確認できました。次に Meta API 連携部分を実装してください。

1. meta_client.py を作成
   - init_api(): FacebookAdsApi.init() を呼ぶ
   - upload_creative(file_path, account_id): 画像/動画を判定して upload。 (object_id, type, thumbnail_hash) を返す
   - create_campaign(name, objective, account_id): Campaign作成。status=PAUSED 固定
   - create_adset(...): AdSet作成。targeting は age_min/age_max/genders/geo_locations から組み立て
   - create_ad_creative(...): AdCreative作成
   - create_ad(...): Ad作成。status=PAUSED 固定

2. main.py を更新
   - --dry-run でないときは meta_client を呼んで実際に入稿
   - 各ステップで「✅ Campaign created (id=xxx)」のような進捗を出す
   - エラー時はそのCampaign/AdSet IDをログに残す

3. 動作確認手順を README.md に書く

ハマりやすいポイント:
- gender は targeting の genders=[1] (男性) [2] (女性) [1,2] (両方) で表現
- geo_locations は {"countries": ["JP"]}
- start_time は ISO 8601形式の文字列をそのまま渡してOK
```
