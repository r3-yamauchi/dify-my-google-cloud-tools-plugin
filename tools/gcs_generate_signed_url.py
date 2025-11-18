"""
場所: tools/gcs_generate_signed_url.py
内容: GCS オブジェクトの署名付き URL (V4) を生成するツール。
目的: 一時的なダウンロード/アップロード URL をフローへ渡し、権限を絞り込む。
"""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from typing import Any

from google.api_core.exceptions import GoogleAPIError, NotFound

from dify_plugin.entities.tool import ToolInvokeMessage

from . import _gcs_base as gcs_base


class GcsGenerateSignedUrl(gcs_base.GcsTool):
    """GCS 署名付き URL 生成ツール。"""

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

        http_method = (tool_parameters.get("http_method") or "GET").upper()
        if http_method not in {"GET", "PUT", "HEAD"}:
            yield self.create_text_message("http_method は GET/PUT/HEAD のいずれかを指定してください。")
            return

        expiry_seconds = int(tool_parameters.get("expires_in", 3600))
        expiry_seconds = max(60, min(expiry_seconds, 604800))
        content_type = tool_parameters.get("content_type")

        blob = client.bucket(bucket_name).blob(object_name)

        try:
            signed_url = blob.generate_signed_url(
                expiration=timedelta(seconds=expiry_seconds),
                method=http_method,
                version="v4",
                content_type=content_type,
            )
        except NotFound:
            yield self.create_text_message(f"gs://{bucket_name}/{object_name} が存在しません。")
            return
        except GoogleAPIError as exc:
            yield self.create_text_message(f"署名付き URL の生成に失敗しました: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            yield self.create_text_message(f"予期しないエラーにより URL を生成できませんでした: {exc}")
            return

        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expiry_seconds)
        payload = {
            "bucket_name": bucket_name,
            "object_name": object_name,
            "http_method": http_method,
            "expires_in": expiry_seconds,
            "expires_at": expires_at.isoformat(),
            "signed_url": signed_url,
        }
        if content_type:
            payload["content_type"] = content_type

        yield self.create_json_message(payload)
        yield self.create_text_message(signed_url)
