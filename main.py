"""
場所: main.py
内容: Dify プラグインの起動ポイントとロギングフィルター初期化。
目的: プロセス開始時に機密情報マスクを有効にし、安全な形でプラグインを実行する。
"""

from dify_plugin import Plugin, DifyPluginEnv

try:  # 実行ディレクトリによってはパッケージパスが解決できないためフォールバックする
    from my_google_cloud_tools.provider.logging_filters import install_sensitive_data_filter
except ModuleNotFoundError:  # pragma: no cover - デバッグ実行専用フォールバック
    from provider.logging_filters import install_sensitive_data_filter

install_sensitive_data_filter()

plugin = Plugin(DifyPluginEnv(MAX_REQUEST_TIMEOUT=120))

if __name__ == '__main__':
    plugin.run()
