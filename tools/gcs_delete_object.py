"""
場所: tools/gcs_delete_object.py
内容: 指定した GCS オブジェクトを削除するツール。
目的: ワークフロー内で不要になったファイルをクリーンアップする。
"""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from google.api_core.exceptions import Forbidden, GoogleAPIError, NotFound

from dify_plugin.entities.tool import ToolInvokeMessage

from . import _gcs_base as gcs_base


class GcsDeleteObject(gcs_base.GcsTool):
    """GCS オブジェクト削除ツール。"""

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

        blob = client.bucket(bucket_name).blob(object_name)

        try:
            blob.delete()
        except NotFound:
            yield self.create_text_message(f"gs://{bucket_name}/{object_name} は存在しません。")
            return
        except Forbidden:
            yield self.create_text_message(f"gs://{bucket_name}/{object_name} を削除する権限がありません。")
            return
        except GoogleAPIError as exc:
            yield self.create_text_message(f"GCS API エラー: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            yield self.create_text_message(f"削除処理に失敗しました: {exc}")
            return

        payload = {
            "bucket_name": bucket_name,
            "object_name": object_name,
            "deleted": True,
        }
        yield self.create_json_message(payload)
        yield self.create_text_message(f"Deleted gs://{bucket_name}/{object_name}")
