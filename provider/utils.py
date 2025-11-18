"""
場所: provider/utils.py
内容: Google Cloud Storage 用のサービスアカウント処理とクライアント管理ユーティリティ。
目的: ツール実行時に一貫した資格情報検証とクライアント再利用を実現する。
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from typing import Any

from google.cloud import storage
from google.oauth2 import service_account


def _clean_optional_str(value: Any) -> Any:
    """Trim空文字列を None に正規化するヘルパー。"""

    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return value


def _runtime_credentials(tool: Any) -> dict[str, Any]:
    """ToolProvider から配布されたランタイム資格情報を取得する。"""

    runtime = getattr(tool, "runtime", None)
    return getattr(runtime, "credentials", {}) or {}


def load_service_account_info(raw_credentials: Any) -> dict[str, Any]:
    """Service Account JSON 文字列/辞書を辞書として返す。"""

    if isinstance(raw_credentials, Mapping):
        info = dict(raw_credentials)
    elif isinstance(raw_credentials, str):
        info = json.loads(raw_credentials)
    else:
        raise ValueError("サービスアカウント情報は JSON 文字列または辞書で指定してください。")

    required_fields = ("client_email", "private_key")
    missing = [field for field in required_fields if not info.get(field)]
    if missing:
        raise ValueError(f"Service Account JSON が不完全です: {', '.join(missing)}")
    return info


def resolve_gcs_context(tool: Any, tool_parameters: dict[str, Any]) -> dict[str, Any]:
    """ツール引数とプロバイダー既定値をマージし GCS 操作用コンテキストを返す。"""

    runtime_credentials = _runtime_credentials(tool)
    raw_service_account = (
        _clean_optional_str(tool_parameters.get("service_account_json"))
        or _clean_optional_str(runtime_credentials.get("gcp_service_account"))
    )
    if not raw_service_account:
        raise ValueError("Service Account JSON が指定されていません。")

    service_account_info = load_service_account_info(raw_service_account)
    project_id = (
        _clean_optional_str(tool_parameters.get("project_id"))
        or _clean_optional_str(runtime_credentials.get("default_project_id"))
        or service_account_info.get("project_id")
    )
    bucket_name = _clean_optional_str(tool_parameters.get("bucket_name")) or _clean_optional_str(runtime_credentials.get("default_bucket"))
    location = _clean_optional_str(tool_parameters.get("bucket_location")) or _clean_optional_str(runtime_credentials.get("default_location"))

    return {
        "service_account": service_account_info,
        "project_id": project_id,
        "bucket_name": bucket_name,
        "bucket_location": location,
    }


def build_storage_client(service_account_info: Mapping[str, Any]) -> storage.Client:
    """Service Account から google-cloud-storage クライアントを構築する。"""

    credentials = service_account.Credentials.from_service_account_info(service_account_info)
    project_id = service_account_info.get("project_id")
    return storage.Client(project=project_id, credentials=credentials)


def build_credential_signature(service_account_info: Mapping[str, Any]) -> tuple[Any, ...]:
    """資格情報が変わったか判定するための署名を生成する。"""

    return (
        service_account_info.get("client_email"),
        service_account_info.get("project_id"),
        service_account_info.get("private_key_id"),
    )


def reset_clients_on_credential_change(
    owner: Any,
    service_account_info: Mapping[str, Any],
    client_attrs: Iterable[str],
    signature_attr: str = "_gcs_client_signature",
) -> None:
    """Service Account が更新された際にキャッシュ済みクライアントを破棄する。"""

    signature = build_credential_signature(service_account_info)
    current_signature = getattr(owner, signature_attr, None)
    if current_signature != signature:
        for attr in client_attrs:
            if hasattr(owner, attr):
                setattr(owner, attr, None)
        setattr(owner, signature_attr, signature)
