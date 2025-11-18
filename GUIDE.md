<!-- where: my_google_cloud_tools/GUIDE.md; what: Google Cloud Tools 利用ガイド; why: 導入・利用手順を整理 -->
# Google Cloud Tools - 利用ガイド

このガイドでは、Google Cloud Storage Tools プラグインを Dify 上でセットアップし、各ツールを呼び出すまでの手順をまとめます。

## 1. 事前準備
1. Google Cloud Console で Storage API を有効化します。
2. `Storage Object Admin` 以上の権限を持つ Service Account を作成します。
3. Service Account の JSON キーをダウンロードし、安全な場所に保存します。
4. 操作用の Cloud Storage バケットを少なくとも 1 つ用意しておきます。

## 2. プラグインのインストールと資格情報の設定
1. Dify の Plugin 管理画面で **Add Plugin** → `my_google_cloud_tools` ディレクトリをアップロードします。
2. 資格情報入力画面で以下を設定します。
   - **Service Account JSON**: 手順 1-3 で取得した JSON をペーストします（空欄でも可。ツール実行時に個別入力可能）。
   - **Project ID (optional)**: Service Account JSON に `project_id` が含まれない場合や別プロジェクトに切り替えたい場合に入力します（内部キーは `default_project_id`）。
   - **バケット名 (任意)**: 日常的に操作するバケット名。ツール引数で `bucket_name` を省略した場合に利用されます（内部キーは `default_bucket`）。
   - **ロケーション (任意)**: バケット作成系のツールを追加する際に参照するロケーション。例: `asia-northeast1`。内部キーは `default_location`。
3. 保存後、`gcs_list_objects` ツールのテスト実行で接続確認を行ってください。

## 3. 各ツールの使い方
| ツール | 必須パラメーター | 出力 | 補足 |
| --- | --- | --- | --- |
| `gcs_list_buckets` | `project_id` (default 可) | JSON (buckets 配列) | 利用可能なバケットを確認。|
| `gcs_list_objects` | `bucket_name` (default 可) | JSON (objects 配列) | `prefix` で疑似フォルダを絞り込み。|
| `gcs_create_bucket` | `bucket_name` | JSON + テキスト | ロケーション/ストレージクラス/Uniform Access を指定可能。|
| `gcs_read_object` | `object_name` | JSON (content + metadata) | `output_format=base64` でバイナリ安全に取得。|
| `gcs_download_object` | `object_name` | blob + JSON + テキスト | Dify ファイルとしてダウンロード結果を受け取れます。|
| `gcs_upload_object` | `input_file` または `text_content` | JSON + テキスト (gs:// or signed URL) | `generate_signed_url` で共有リンクを同時に取得。|
| `gcs_delete_object` | `object_name` | JSON + テキスト | 存在しない場合はエラーを返します。|
| `gcs_generate_signed_url` | `object_name` | JSON + テキスト (URL) | `http_method` に `PUT` を指定するとアップロード用 URL を生成。|

## 4. トラブルシューティング
- **PermissionDenied**: Service Account に Bucket へのアクセス権 (`roles/storage.objectAdmin`) が無い可能性があります。IAM 設定を確認してください。
- **NotFound**: `bucket_name` または `object_name` が誤っているか、リージョンが異なるバケットを参照しています。
- **InvalidArgument: Signed URL**: `http_method` に `GET/PUT/HEAD` 以外を指定していないか確認してください。

## 5. ローカル開発とテスト
```bash
uv pip install -r my_google_cloud_tools/requirements.txt
pytest tests/test_provider_my_google_cloud_tools.py
pytest tests/tools/test_gcs_list_buckets.py
pytest tests/tools/test_gcs_list_objects.py
pytest tests/tools/test_gcs_download_object.py
pytest tests/tools/test_gcs_create_bucket.py
```

## 6. 今後の拡張アイデア
- バケット作成/バージョニング切替ツールの追加
- BigQuery や Vertex AI とのハイブリッドワークフロー

不明点があれば `gcs_tool_plugin_plan.md` の未確定事項を参照し、要件を詰めてから実装を進めてください。
