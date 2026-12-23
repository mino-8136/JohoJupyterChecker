"""画面テスト用のサーバー。

使い方: python e2e/server.py <online|offline> <ポート番号>
  online  : 課題データは配信元ではなく、手元の docs フォルダから返す。
  offline : e2e/docs フォルダの課題を使う。外部への通信はすべて失敗させる。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import main  # noqa: E402
from utils.local_api_guard import protect_local_api  # noqa: E402

MODE, PORT = sys.argv[1], int(sys.argv[2])
BASE_URL = "https://mino-8136.github.io/JohoJupyterChecker/"


def open_local_docs(url):
    if MODE == "offline":
        raise AssertionError(f"オフラインなのに通信しようとしました: {url}")
    if not url.startswith(BASE_URL):
        raise ValueError(f"想定外のURLです: {url}")
    return (ROOT / "docs" / url[len(BASE_URL):]).open("rb")


main.urllib.request.urlopen = open_local_docs
main.is_offline = MODE == "offline"
main.docs_dir = lambda: ROOT / "e2e" / "docs"
protect_local_api(main.app, "e2e-token", PORT)
main.app.run(host="127.0.0.1", port=PORT)
