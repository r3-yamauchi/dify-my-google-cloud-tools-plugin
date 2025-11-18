"""
場所: tools/gcs_download_object.py
内容: GCS オブジェクトをダウンロードし、Dify の blob メッセージとして返すツール。
目的: GCS 上のファイルを後続ノードがそのまま扱えるようにする。
"""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from google.api_core.exceptions import Forbidden, GoogleAPIError, NotFound

from dify_plugin.entities.tool import ToolInvokeMessage

from . import _gcs_base as gcs_base


class GcsDownloadObject(gcs_base.GcsTool):
    """GCS オブジェクトを取得し blob / JSON / テキストで返す。"""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client, context = self._client_and_context(tool_parameters)
        bucket_name = tool_parameters.get("bucket_name") or context.get("bucket_name")
        if not bucket_name:
            yield self.create_text_message("bucket_name を指定するか、default_bucket を設定してください。")
            return

        object_name = tool_parameters.get("object_name")
        if not object_name:
            yield self.create_text_message("object_name は必須です。")
            return

        requested_filename = tool_parameters.get("output_filename")
        blob = client.bucket(bucket_name).blob(object_name)

        try:
            file_bytes = blob.download_as_bytes()
        except NotFound:
            yield self.create_text_message(f"gs://{bucket_name}/{object_name} が存在しません。")
            return
        except Forbidden:
            yield self.create_text_message(f"gs://{bucket_name}/{object_name} へのアクセス権がありません。")
            return
        except GoogleAPIError as exc:
            yield self.create_text_message(f"GCS API エラー: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            yield self.create_text_message(f"オブジェクトのダウンロードに失敗しました: {exc}")
            return

        filename = (requested_filename or object_name.split("/")[-1] or object_name or "gcs-object").strip() or "gcs-object"
        content_type = getattr(blob, "content_type", None) or "application/octet-stream"
        gs_uri = f"gs://{bucket_name}/{object_name}"
        updated_at = getattr(blob, "updated", None)
        size = getattr(blob, "size", None) or len(file_bytes)

        blob_meta = {
            "filename": filename,
            "mime_type": content_type,
            "gs_uri": gs_uri,
        }
        yield self.create_blob_message(file_bytes, meta=blob_meta)  # type: ignore[arg-type]

        payload = {
            "bucket_name": bucket_name,
            "object_name": object_name,
            "gs_uri": gs_uri,
            "content_type": content_type,
            "size": size,
            "md5_hash": getattr(blob, "md5_hash", None),
            "updated": updated_at.isoformat() if updated_at else None,
        }
        yield self.create_json_message(payload)
        yield self.create_text_message(f"Downloaded {gs_uri} ({size} bytes)")
