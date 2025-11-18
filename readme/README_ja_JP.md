<!-- where: my_google_cloud_tools/readme/README_ja_JP.md; what: 日本語 README; why: 日本語話者向けの概要共有 -->
# Google Cloud Tools

**Author:** r3-yamauchi  
**Version:** 0.0.1  
**Type:** tool

## 概要
このプラグインは Google Cloud Storage (GCS) を Dify から直接操作するための最小ツールセットです。リポジトリ内には GCS 向けコードのみが残り、過去に参考にしていた AWS 向けプラグインは削除済みです。Service Account JSON を 1 度設定すれば、同じ認証情報で以下の操作を行えます。

[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/r3-yamauchi/dify-my-google-cloud-tools-plugin)

- プロジェクト内バケットの一覧 (`gcs_list_buckets`)
- バケット内オブジェクトの一覧 (`gcs_list_objects`)
- バケット作成 (`gcs_create_bucket`)
- オブジェクトの内容取得 (`gcs_read_object`)
- オブジェクトのファイルとしてのダウンロード (`gcs_download_object`)
- ファイル/テキストのアップロード (`gcs_upload_object`)
- オブジェクト削除 (`gcs_delete_object`)
- 署名付き URL 発行 (`gcs_generate_signed_url`)

## 導入手順
1. Google Cloud Console で Storage API を有効化し、`Storage Object Admin` 権限を持つ Service Account を作成。
2. Service Account の JSON キーをダウンロード。
3. Dify の Plugin 画面から `my_google_cloud_tools` ディレクトリを追加し、以下を入力。
   - **Service Account JSON**: JSON の全文 (任意)
   - **Project ID (optional)**: JSON に `project_id` がない場合の補完値や別プロジェクトを指定したいときに入力
   - **バケット名 (任意)**: 既定で操作したいバケット
   - **ロケーション (任意)**: バケット作成系ツールで使いたいロケーション (例: `asia-northeast1`)
   - 備考: プロバイダーで空欄にした場合も、各ツールフォームの `Service Account JSON` フィールドから個別に貼り付けできます。
4. `gcs_list_objects` をテスト実行して接続確認。

## 使い方のポイント
- 各ツールの `bucket_name` は未指定でもプロバイダー設定の「バケット名 (任意)」を利用できます。
- `gcs_upload_object` は `input_file` (フォーム) と `text_content` (LLM) の両方を受け付け、同時指定時はファイルを優先します。
- 署名付き URL の有効期限は 60〜604800 秒の範囲内で指定してください。

## テスト
```bash
uv pip install -r my_google_cloud_tools/requirements.txt
pytest tests/test_provider_my_google_cloud_tools.py
pytest tests/tools/test_gcs_list_buckets.py
pytest tests/tools/test_gcs_list_objects.py
pytest tests/tools/test_gcs_download_object.py
pytest tests/tools/test_gcs_create_bucket.py
```

詳細な指示や将来の拡張計画は `gcs_tool_plugin_plan.md` を参照してください。
