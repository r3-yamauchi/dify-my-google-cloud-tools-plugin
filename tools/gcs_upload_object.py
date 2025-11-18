"""
場所: tools/gcs_upload_object.py
内容: Dify の入力ファイルやテキストを Google Cloud Storage にアップロードするツール。
目的: ワークフローで生成した成果物を GCS に保存し、URI や署名付き URL を後続処理に渡す。
"""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import timedelta
from typing import Any

from google.api_core.exceptions import Forbidden, GoogleAPIError, NotFound

from dify_plugin.entities.tool import ToolInvokeMessage

from . import _gcs_base as gcs_base


class GcsUploadObject(gcs_base.GcsTool):
    """GCS へのアップロードツール。"""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client, context = self._client_and_context(tool_parameters)
        bucket_name = tool_parameters.get("bucket_name") or context.get("bucket_name")
        if not bucket_name:
            yield self.create_text_message("bucket_name を指定するか、default_bucket を設定してください。")
            return

        object_name = tool_parameters.get("object_name")
        input_file = tool_parameters.get("input_file")
        text_content = tool_parameters.get("text_content")

        if not input_file and not text_content:
            yield self.create_text_message("input_file もしくは text_content のいずれかを指定してください。")
            return

        if not object_name:
            if input_file and getattr(input_file, "filename", None):
                object_name = input_file.filename
            else:
                object_name = f"dify-upload-{uuid.uuid4().hex}"
        object_name = object_name.lstrip("/")

        encoding = tool_parameters.get("text_encoding") or "utf-8"
        content_type = tool_parameters.get("content_type")
        payload_bytes: bytes

        if input_file:
            try:
                payload_bytes = input_file.blob  # type: ignore[attr-defined]
            except Exception as exc:  # noqa: BLE001
                yield self.create_text_message(f"input_file の読み込みに失敗しました: {exc}")
                return
            content_type = content_type or getattr(input_file, "mime_type", "application/octet-stream")
        else:
            try:
                payload_bytes = text_content.encode(encoding)  # type: ignore[union-attr]
            except Exception as exc:  # noqa: BLE001
                yield self.create_text_message(f"text_content を {encoding} でエンコードできません: {exc}")
                return
            content_type = content_type or "text/plain"

        blob = client.bucket(bucket_name).blob(object_name)

        try:
            blob.upload_from_string(payload_bytes, content_type=content_type)
        except NotFound:
            yield self.create_text_message(f"Bucket '{bucket_name}' が存在しないか、権限が不足しています。")
            return
        except Forbidden:
            yield self.create_text_message(f"Bucket '{bucket_name}' への書き込み権限がありません。")
            return
        except GoogleAPIError as exc:
            yield self.create_text_message(f"GCS へのアップロードに失敗しました: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            yield self.create_text_message(f"予期しないエラーによりアップロードに失敗しました: {exc}")
            return

        gs_uri = f"gs://{bucket_name}/{object_name}"
        result_payload: dict[str, Any] = {
            "bucket_name": bucket_name,
            "object_name": object_name,
            "content_type": content_type,
            "size": len(payload_bytes),
            "gs_uri": gs_uri,
        }

        if tool_parameters.get("generate_signed_url"):
            expiry_seconds = int(tool_parameters.get("presign_expiry", 3600))
            expiry_seconds = max(60, min(expiry_seconds, 604800))  # max 7 days
            try:
                signed_url = blob.generate_signed_url(expiration=timedelta(seconds=expiry_seconds))
            except GoogleAPIError as exc:
                yield self.create_text_message(f"アップロード成功後の署名付き URL 生成に失敗しました: {exc}")
                return
            result_payload["signed_url"] = signed_url
            result_payload["signed_url_expires_in"] = expiry_seconds
            yield self.create_json_message(result_payload)
            yield self.create_text_message(signed_url)
            return

        yield self.create_json_message(result_payload)
        yield self.create_text_message(gs_uri)
