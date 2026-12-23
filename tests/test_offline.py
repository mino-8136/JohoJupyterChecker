"""オンラインとオフラインの切り替えと、docs フォルダの読み込みを確認する。"""
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from flask.testing import FlaskClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils import file_utils  # noqa: E402
from utils.local_api_guard import protect_local_api  # noqa: E402

PORT = 5000
ASSIGNMENT = {"id": "1", "title": "課題", "description": "", "problems": []}


class AppScreen(FlaskClient):
    """アプリの画面と同じ宛先と合言葉で依頼する"""

    def open(self, *args, headers=None, **kwargs):
        headers = {"X-App-Token": "token", **(headers or {})}
        return super().open(*args, headers=headers, base_url=f"http://localhost:{PORT}", **kwargs)


def write_json(path, data=ASSIGNMENT, encoding="utf-8"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding=encoding)


@pytest.fixture
def docs(tmp_path):
    docs = tmp_path / "docs"
    write_json(docs / "コースB" / "02.json")
    write_json(docs / "コースB" / "01.json")
    write_json(docs / "courseA" / "week1.json")
    # 以下は一覧に出ないもの
    write_json(docs / "course_list.json", {"courses": {}})
    write_json(docs / "courseA" / "week0_template.json")
    (docs / "courseA" / "week1.ipynb").write_text("{}", encoding="utf-8")
    (docs / "empty").mkdir()
    write_json(tmp_path / "secret.json", {"secret": True})
    write_json(tmp_path / "outside" / "secret.json", {"secret": True})
    return docs


@pytest.fixture
def client(docs, monkeypatch):
    main = importlib.reload(importlib.import_module("main"))
    protect_local_api(main.app, "token", PORT)
    monkeypatch.setattr(main, "is_offline", True)
    monkeypatch.setattr(main, "docs_dir", lambda: docs)

    def no_network(*args, **kwargs):
        raise AssertionError("オフラインなのに通信しようとしました")

    monkeypatch.setattr(main.urllib.request, "urlopen", no_network)
    main.app.test_client_class = AppScreen
    return main.app.test_client()


def load(client, url):
    return client.post("/api/assignments", json={"url": url})


def test_exeは隣にdocsフォルダがあるときだけオフラインになる(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "unpacked"), raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "app" / "checker.exe"))
    (tmp_path / "app").mkdir()
    assert file_utils.use_offline([]) is False
    (tmp_path / "app" / "docs").write_text("フォルダではないファイル", encoding="utf-8")
    assert file_utils.use_offline([]) is False
    (tmp_path / "app" / "docs").unlink()
    (tmp_path / "app" / "docs").mkdir()
    assert file_utils.use_offline([]) is True


def test_開発時は起動時の指定で決まる():
    assert file_utils.use_offline(["main.py", "--dev"]) is False
    assert file_utils.use_offline(["main.py", "--dev", "--offline"]) is True


def test_フォルダ構成からオンラインと同じ形の一覧を作る(client):
    assert client.get("/api/courses").json == {
        "courses": {
            "courseA": {"assignments": [{"filename": "week1.json", "url": "courseA/week1.json"}]},
            "コースB": {
                "assignments": [
                    {"filename": "01.json", "url": "コースB/01.json"},
                    {"filename": "02.json", "url": "コースB/02.json"},
                ]
            },
        }
    }


def test_docsフォルダがなければ一覧は空になる(tmp_path):
    assert file_utils.generate_course_structure(tmp_path / "none") == {"courses": {}}


def test_一覧の課題を読み込める(client):
    response = load(client, "コースB/01.json")
    assert response.status_code == 200
    assert response.json == ASSIGNMENT


def test_BOM付きのファイルも読み込める(client, docs):
    write_json(docs / "courseA" / "bom.json", encoding="utf-8-sig")
    assert load(client, "courseA/bom.json").json == ASSIGNMENT


@pytest.mark.parametrize(
    "content",
    [
        pytest.param("{ まちがい".encode(), id="書きまちがい"),
        pytest.param('{"title": "課題"}'.encode("cp932"), id="文字コードが違う"),
    ],
)
def test_形式が正しくない課題はエラーを返す(client, docs, content):
    (docs / "courseA" / "broken.json").write_bytes(content)
    response = load(client, "courseA/broken.json")
    assert response.status_code == 500
    assert "error" in response.json


@pytest.mark.parametrize(
    "url",
    [
        "../secret.json",
        "..\\secret.json",
        "courseA/../../secret.json",
        "../outside/secret.json",
        "course_list.json",
        "courseA/week1.ipynb",
        "file:///C:/Windows/win.ini",
        "https://example.com/a.json",
        "",
        None,
        ["courseA/week1.json"],
    ],
)
def test_一覧にないファイルは読めない(client, url):
    assert load(client, url).status_code == 404


def test_絶対パスでもdocsの外は読めない(client, docs):
    assert load(client, str(docs.parent / "secret.json")).status_code == 404


@pytest.mark.skipif(os.name != "nt", reason="Windows のフォルダのリンクを使う")
def test_リンクを使ってもdocsの外は読めない(client, docs):
    link = docs / "linked"
    subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(docs.parent / "outside")], check=True, capture_output=True)
    assert (link / "secret.json").is_file()
    assert "linked" not in client.get("/api/courses").json["courses"]
    assert load(client, "linked/secret.json").status_code == 404


@pytest.mark.parametrize("offline, expected", [(True, "offline"), (False, "online")])
def test_動作モードを返す(client, monkeypatch, offline, expected):
    monkeypatch.setattr(sys.modules["main"], "is_offline", offline)
    assert client.get("/api/mode").json == {"mode": expected}


@pytest.mark.parametrize("path", ["/api/mode", "/api/courses"])
def test_合言葉がなければ断る(client, path):
    assert client.get(path, headers={"X-App-Token": ""}).status_code == 403
