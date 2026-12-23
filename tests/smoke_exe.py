"""作成した exe を起動し、次のことを確認する。

- 画面を返し、合言葉のない依頼を断ること
- 隣に docs フォルダがなければオンライン、あればオフラインで動くこと
- オフラインでは、ネット接続なしで課題を読み込めること

exe は一時フォルダにコピーしてから起動するため、元の場所に docs があっても影響しない。

使い方: python tests/smoke_exe.py <exeのパス>
"""
import csv
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def run(*command):
    return subprocess.run(command, capture_output=True, text=True, errors="replace").stdout


def descendants(root_pid):
    script = "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId | ConvertTo-Csv -NoTypeInformation"
    rows = csv.DictReader(run("powershell", "-NoProfile", "-Command", script).splitlines())
    parents = {int(r["ProcessId"]): int(r["ParentProcessId"]) for r in rows}
    found = {root_pid}
    while True:
        added = {pid for pid, parent in parents.items() if parent in found} - found
        if not added:
            return found
        found |= added


def listening_ports(pids):
    ports = set()
    for line in run("netstat", "-ano", "-p", "TCP").splitlines():
        columns = line.split()
        if len(columns) == 5 and columns[2] == "0.0.0.0:0" and int(columns[4]) in pids:
            ports.add(columns[1])
    return ports


def status(url, **kwargs):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, **kwargs), timeout=5) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, b""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for(find, process, message, seconds=60):
    deadline = time.time() + seconds
    while time.time() < deadline:
        assert process.poll() is None, "exe が途中で終了しました"
        found = find()
        if found:
            return found
        time.sleep(0.5)
    raise AssertionError(message)


def find_app(process):
    """アプリの画面を返しているアドレスを探す"""
    for address in listening_ports(descendants(process.pid)):
        if address.startswith("127.0.0.1:"):
            try:
                code, body = status(f"http://{address}/")
            except OSError:
                continue
            if code == 200 and b'id="app"' in body:
                return address


def find_token(debug_port):
    """画面のURLに入っている合言葉を、WebView2 の開発者向け機能で読み取る"""
    try:
        _, body = status(f"http://127.0.0.1:{debug_port}/json")
    except OSError:
        return None
    for page in json.loads(body):
        fragment = urllib.parse.urlsplit(page["url"]).fragment
        if fragment.startswith("token="):
            return fragment.removeprefix("token=")


def check(exe, folder, docs=None):
    folder.mkdir()
    exe = Path(shutil.copy(exe, folder))
    if docs:
        shutil.copytree(docs, folder / "docs")

    debug_port = free_port()
    env = {**os.environ, "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": f"--remote-debugging-port={debug_port}"}
    if docs:
        # 存在しない中継先を指定して、PC の外への通信をすべて失敗させる
        env.update({name: "http://127.0.0.1:9" for name in ("HTTP_PROXY", "HTTPS_PROXY")}, NO_PROXY="localhost,127.0.0.1")
    process = subprocess.Popen([str(exe)], env=env)
    try:
        address = wait_for(lambda: find_app(process), process, "アプリの画面が返ってきませんでした")
        assert status(f"http://{address}/api/submit", data=b"", method="POST")[0] == 403
        assert status(f"http://{address}/api/mode")[0] == 403

        token = wait_for(lambda: find_token(debug_port), process, "アプリの画面が開きませんでした")

        def call(path, data=None):
            headers = {"X-App-Token": token, "Content-Type": "application/json"}
            body = None if data is None else json.dumps(data).encode()
            code, body = status(f"http://{address}{path}", headers=headers, data=body)
            assert code == 200, f"{path} が {code} を返しました"
            return json.loads(body)

        assert call("/api/mode") == {"mode": "offline" if docs else "online"}
        if docs:
            courses = call("/api/courses")["courses"]
            assert courses, "docs フォルダの課題が見つかりませんでした"
            for course in courses.values():
                for assignment in course["assignments"]:
                    assert call("/api/assignments", {"url": assignment["url"]})["problems"]
        time.sleep(3)
        assert process.poll() is None, "exe が途中で終了しました"
    finally:
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
        process.wait()


def main():
    exe = Path(sys.argv[1]).resolve()
    docs = Path(__file__).resolve().parents[1] / "docs"
    # 終了直後はファイルが使用中のことがあるため、一時フォルダを消せなくても失敗にしない
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        with ThreadPoolExecutor() as pool:
            online = pool.submit(check, exe, Path(tmp) / "online")
            offline = pool.submit(check, exe, Path(tmp) / "offline", docs)
        online.result()
        print("OK: docs なし → オンラインで起動し、合言葉のない依頼を断りました")
        offline.result()
        print("OK: docs あり → オフラインで起動し、ネット接続なしで課題を読み込みました")


if __name__ == "__main__":
    main()
