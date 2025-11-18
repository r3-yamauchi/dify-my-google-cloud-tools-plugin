"""
場所: provider/my_google_cloud_tools.py
内容: Google Cloud Storage ツールプロバイダーの資格情報検証ロジック。
目的: Dify から渡される Service Account およびデフォルト設定を安全にチェックする。
"""

from __future__ import annotations

from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from .utils import load_service_account_info


class MyGoogleCloudToolsProvider(ToolProvider):
    """GCS 用 ToolProvider 実装。"""

    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            raw_service_account = credentials.get("gcp_service_account")
            if isinstance(raw_service_account, str):
                raw_service_account = raw_service_account.strip() or None

            if raw_service_account:
                load_service_account_info(raw_service_account)

            for field_name in ("default_project_id", "default_bucket", "default_location"):
                if field_name in credentials:
                    value = credentials.get(field_name)
                    if value is None:
                        continue
                    if isinstance(value, str) and not value.strip():
                        raise ValueError(f"{field_name} は空文字列にできません。")

        except Exception as exc:
            raise ToolProviderCredentialValidationError(str(exc)) from exc
