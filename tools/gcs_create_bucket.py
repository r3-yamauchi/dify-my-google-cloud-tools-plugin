"""
場所: tools/gcs_create_bucket.py
内容: 新しい GCS バケットを作成するツール。
目的: Dify フロー内から即座にバケットを作成し、後続ツールで利用できるようにする。
"""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from google.api_core.exceptions import Conflict, Forbidden, GoogleAPIError

from dify_plugin.entities.tool import ToolInvokeMessage

from . import _gcs_base as gcs_base


class GcsCreateBucket(gcs_base.GcsTool):
    """GCS バケット作成ツール。"""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client, context = self._client_and_context(tool_parameters)

        bucket_name = (tool_parameters.get("bucket_name") or "").strip()
        if not bucket_name:
            yield self.create_text_message("bucket_name は必須です。")
            return

        project_id = context.get("project_id")
        if not project_id:
            yield self.create_text_message("Project ID が特定できません。provider 設定または Service Account JSON を確認してください。")
            return

        location = (tool_parameters.get("location") or context.get("bucket_location") or "US").upper()
        storage_class = (tool_parameters.get("storage_class") or "STANDARD").upper()
        uniform_access = bool(tool_parameters.get("uniform_bucket_level_access", True))

        bucket = client.bucket(bucket_name)
        bucket.location = location
        bucket.storage_class = storage_class
        bucket.iam_configuration.uniform_bucket_level_access_enabled = uniform_access  # type: ignore[attr-defined]

        try:
            created_bucket = client.create_bucket(bucket, project=project_id)
        except Conflict:
            yield self.create_text_message(f"バケット '{bucket_name}' は既に存在します。別名を指定してください。")
            return
        except Forbidden as exc:
            yield self.create_text_message(f"バケット作成権限がありません: {exc}")
            return
        except GoogleAPIError as exc:
            yield self.create_text_message(f"GCS API エラー: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            yield self.create_text_message(f"バケット作成に失敗しました: {exc}")
            return

        payload = {
            "bucket_name": created_bucket.name,
            "project_id": project_id,
            "location": created_bucket.location,
            "storage_class": created_bucket.storage_class,
            "uniform_bucket_level_access": uniform_access,
            "created_at": getattr(created_bucket, "time_created", None).isoformat() if getattr(created_bucket, "time_created", None) else None,
        }
        yield self.create_json_message(payload)
        yield self.create_text_message(f"Bucket gs://{bucket_name} を {location} / {storage_class} で作成しました。")
