"""採点APIが、アプリの画面以外からの依頼を断ることを確認する。"""
import importlib
import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils.local_api_guard import generate_token, protect_local_api  # noqa: E402

PORT = 5000
HOST = f"localhost:{PORT}"


@pytest.fixture
def token():
    return generate_token()


@pytest.fixture
def client(token):
    main = importlib.reload(importlib.import_module("main"))
    protect_local_api(main.app, token, PORT)
    return main.app.test_client()


def submit(client, marker, headers):
    """実行されると marker ファイルを作るノートブックを、採点に出す"""
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {},
        "cells": [
            {"cell_type": "markdown", "id": "a", "metadata": {}, "source": "## 演習問題"},
            {
                "cell_type": "code",
                "id": "b",
                "metadata": {},
                "outputs": [],
                "execution_count": None,
                "source": f"open({str(marker)!r}, 'w').close()\nprint('こんにちは')",
            },
        ],
    }
    problems = [{"name": "課題1", "testCases": [{"input": "", "output": "こんにちは\n"}]}]
    return client.post(
        "/api/submit",
        data={
            "file": (io.BytesIO(json.dumps(notebook).encode()), "a.ipynb"),
            "assignments": json.dumps({"problems": problems}),
        },
        headers={"Host": HOST, **headers},
    )


def test_アプリの画面からの依頼は採点される(client, token, tmp_path):
    marker = tmp_path / "executed"
    response = submit(client, marker, {"X-App-Token": token, "Origin": f"http://{HOST}"})
    assert response.status_code == 200
    assert response.json[0]["results"][0]["status"] == "正解"
    assert marker.exists()


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({}, id="合言葉なし"),
        pytest.param({"X-App-Token": "wrong"}, id="合言葉が違う"),
        pytest.param({"X-App-Token": "まちがい".encode().decode("latin-1")}, id="合言葉が英数字以外"),
        pytest.param({"Origin": "https://evil.example"}, id="別サイトから"),
    ],
)
def test_外部からの依頼はコードを実行せずに断る(client, tmp_path, headers):
    marker = tmp_path / "executed"
    assert submit(client, marker, headers).status_code == 403
    assert not marker.exists()


def test_合言葉が正しくても別サイトからなら断る(client, token, tmp_path):
    marker = tmp_path / "executed"
    headers = {"X-App-Token": token, "Origin": "https://evil.example"}
    assert submit(client, marker, headers).status_code == 403
    assert not marker.exists()


def test_別のドメイン名を使ったアクセスを断る(client, token):
    headers = {"Host": f"evil.example:{PORT}", "X-App-Token": token}
    assert client.get("/", headers=headers).status_code == 403
    assert client.get("/api/courses", headers=headers).status_code == 403


def test_他のサイトに返事を読む許可を出さない(client):
    response = client.options("/api/submit", headers={"Host": HOST, "Origin": "https://evil.example"})
    assert "Access-Control-Allow-Origin" not in response.headers


def test_合言葉は毎回変わる():
    assert generate_token() != generate_token()
