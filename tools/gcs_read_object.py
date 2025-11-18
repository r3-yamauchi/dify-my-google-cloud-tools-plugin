"""
場所: tools/gcs_read_object.py
内容: GCS バケットからオブジェクトを読み取り、テキストまたは Base64 で返すツール。
目的: フロー内で保存済みオブジェクトの中身を参照し、LLM に渡す。
"""

from __future__ import annotations

import base64
from collections.abc import Generator
from typing import Any

from google.api_core.exceptions import Forbidden, GoogleAPIError, NotFound

from dify_plugin.entities.tool import ToolInvokeMessage

from . import _gcs_base as gcs_base


class GcsReadObject(gcs_base.GcsTool):
    """GCS オブジェクト読み取りツール。"""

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

        output_format = (tool_parameters.get("output_format") or "text").lower()
        encoding = tool_parameters.get("text_encoding") or "utf-8"
        if output_format not in {"text", "base64"}:
            yield self.create_text_message("output_format は 'text' もしくは 'base64' を指定してください。")
            return

        blob = client.bucket(bucket_name).blob(object_name)

        try:
            if output_format == "text":
                content = blob.download_as_text(encoding=encoding)
            else:
                raw_bytes = blob.download_as_bytes()
                content = base64.b64encode(raw_bytes).decode("ascii")

            payload = {
                "bucket_name": bucket_name,
                "object_name": object_name,
                "size": blob.size,
                "content_type": blob.content_type,
                "md5_hash": blob.md5_hash,
                "content": content,
                "output_format": output_format,
            }
            yield self.create_json_message(payload)
        except NotFound:
            yield self.create_text_message(f"gs://{bucket_name}/{object_name} が存在しません。")
        except Forbidden:
            yield self.create_text_message(f"gs://{bucket_name}/{object_name} へのアクセス権がありません。")
        except GoogleAPIError as exc:
            yield self.create_text_message(f"GCS API エラー: {exc}")
        except UnicodeDecodeError as exc:
            yield self.create_text_message(f"指定したエンコーディング '{encoding}' でデコードできません: {exc}")
        except Exception as exc:  # noqa: BLE001
            yield self.create_text_message(f"オブジェクトの取得に失敗しました: {exc}")
