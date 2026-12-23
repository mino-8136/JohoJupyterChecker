"""画面テスト用のサーバー。課題データは配信元ではなく、手元の docs フォルダから返す。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import main  # noqa: E402
from utils.local_api_guard import protect_local_api  # noqa: E402

PORT = 5055
BASE_URL = "https://mino-8136.github.io/JohoJupyterChecker/"


def open_local_docs(url):
    if not url.startswith(BASE_URL):
        raise ValueError(f"想定外のURLです: {url}")
    return (ROOT / "docs" / url[len(BASE_URL):]).open("rb")


main.urllib.request.urlopen = open_local_docs
protect_local_api(main.app, "e2e-token", PORT)
main.app.run(host="127.0.0.1", port=PORT)
