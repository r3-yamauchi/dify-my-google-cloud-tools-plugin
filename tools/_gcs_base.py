"""
場所: tools/_gcs_base.py
内容: GCS ツールの共通処理 (資格情報解決とクライアント初期化)。
目的: 各ツールでの重複実装を避け、安全に Service Account を扱う。
"""

from __future__ import annotations

from typing import Any, Tuple

from dify_plugin import Tool

try:  # pytest 実行時と単体スクリプト実行時の両方で動くようにフォールバックを用意
    from my_google_cloud_tools.provider.utils import (
        build_storage_client,
        reset_clients_on_credential_change,
        resolve_gcs_context,
    )
except ModuleNotFoundError:  # pragma: no cover - script パス向け
    from provider.utils import (  # type: ignore[F401]
        build_storage_client,
        reset_clients_on_credential_change,
        resolve_gcs_context,
    )


class GcsTool(Tool):
    """Google Cloud Storage ツール共通の基底クラス。"""

    storage_client = None

    def _client_and_context(self, tool_parameters: dict[str, Any]) -> Tuple[Any, dict[str, Any]]:
        """資格情報を解決し、共有クライアントとコンテキストを返す。"""

        context = resolve_gcs_context(self, tool_parameters)
        reset_clients_on_credential_change(self, context["service_account"], ["storage_client"])
        if self.storage_client is None:
            self.storage_client = build_storage_client(context["service_account"])

        return self.storage_client, context
