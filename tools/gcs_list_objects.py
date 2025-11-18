"""
場所: tools/gcs_list_objects.py
内容: 指定した GCS バケット内のオブジェクト一覧を取得するツール。
目的: バケット内容を LLM やフローから素早く把握し、後続処理の分岐に利用する。
"""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from google.api_core.exceptions import Forbidden, GoogleAPIError, NotFound

from dify_plugin.entities.tool import ToolInvokeMessage

from . import _gcs_base as gcs_base


class GcsListObjects(gcs_base.GcsTool):
    """GCS バケットの一覧取得ツール。"""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client, context = self._client_and_context(tool_parameters)
        bucket_name = tool_parameters.get("bucket_name") or context.get("bucket_name")
        if not bucket_name:
            yield self.create_text_message("bucket_name を指定するか、プロバイダーの default_bucket を設定してください。")
            return

        prefix = tool_parameters.get("prefix") or None
        max_results = int(tool_parameters.get("max_results", 50))
        max_results = max(1, min(max_results, 1000))
        include_metadata = bool(tool_parameters.get("include_metadata", False))

        try:
            blobs = client.list_blobs(bucket_name, prefix=prefix, max_results=max_results)
            objects: list[dict[str, Any]] = []
            for blob in blobs:
                record: dict[str, Any] = {
                    "name": blob.name,
                    "size": blob.size,
                    "updated": blob.updated.isoformat() if getattr(blob, "updated", None) else None,
                }
                if include_metadata:
                    record.update(
                        {
                            "content_type": getattr(blob, "content_type", None),
                            "storage_class": getattr(blob, "storage_class", None),
                            "crc32c": getattr(blob, "crc32c", None),
                            "md5_hash": getattr(blob, "md5_hash", None),
                        }
                    )
                objects.append(record)

            payload = {
                "bucket_name": bucket_name,
                "object_count": len(objects),
                "objects": objects,
            }
            yield self.create_json_message(payload)
        except NotFound:
            yield self.create_text_message(f"Bucket '{bucket_name}' が見つかりません。")
        except Forbidden:
            yield self.create_text_message(f"Bucket '{bucket_name}' へのアクセス権がありません。")
        except GoogleAPIError as exc:
            yield self.create_text_message(f"GCS API 呼び出しでエラーが発生しました: {exc}")
        except Exception as exc:  # noqa: BLE001
            yield self.create_text_message(f"予期しないエラーが発生しました: {exc}")
