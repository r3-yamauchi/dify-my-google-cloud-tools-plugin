"""
場所: tools/gcs_list_buckets.py
内容: プロジェクト内の GCS バケット一覧を取得するツール。
目的: Dify フローから利用可能なバケットを把握し、後続ツールの入力補助に使う。
"""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from google.api_core.exceptions import Forbidden, GoogleAPIError

from dify_plugin.entities.tool import ToolInvokeMessage

from . import _gcs_base as gcs_base


class GcsListBuckets(gcs_base.GcsTool):
    """GCS バケット一覧取得ツール。"""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client, context = self._client_and_context(tool_parameters)
        project_id = tool_parameters.get("project_id") or context.get("project_id")
        if not project_id:
            yield self.create_text_message("Project ID が特定できません。provider 設定または Service Account JSON を確認してください。")
            return

        max_results = int(tool_parameters.get("max_results", 50))
        max_results = max(1, min(max_results, 500))
        show_locations = bool(tool_parameters.get("show_locations", True))

        try:
            buckets_iter = client.list_buckets(project=project_id, max_results=max_results)
            buckets: list[dict[str, Any]] = []
            for bucket in buckets_iter:
                entry: dict[str, Any] = {
                    "name": bucket.name,
                    "storage_class": bucket.storage_class,
                    "created_at": getattr(bucket, "time_created", None).isoformat() if getattr(bucket, "time_created", None) else None,
                }
                if show_locations:
                    entry["location"] = bucket.location
                buckets.append(entry)
        except Forbidden as exc:
            yield self.create_text_message(f"プロジェクト '{project_id}' のバケットにアクセスする権限がありません: {exc}")
            return
        except GoogleAPIError as exc:
            yield self.create_text_message(f"GCS API エラー: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            yield self.create_text_message(f"バケット一覧の取得に失敗しました: {exc}")
            return

        payload = {
            "project_id": project_id,
            "bucket_count": len(buckets),
            "buckets": buckets,
        }
        yield self.create_json_message(payload)
