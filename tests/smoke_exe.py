"""作成した exe を起動し、次のことを確認する。

- 画面を返し、合言葉のない依頼を断ること
- 隣に docs フォルダがなければオンライン、あればオフラインで動くこと
- オフラインでは、ネット接続なしで課題を読み込めること

どちらも PC の外への通信を止めて起動し、アプリの画面が送った依頼の記録で判定する。
exe は一時フォルダにコピーしてから起動するため、元の場所に docs があっても影響しない。

使い方: python tests/smoke_exe.py <exeのパス>
"""
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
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


def check(exe, folder, docs=None):
    folder.mkdir()
    exe = Path(shutil.copy(exe, folder))
    if docs:
        shutil.copytree(docs, folder / "docs")

    # 存在しない中継先を指定して、アプリから PC の外への通信をすべて失敗させる
    dead = "http://127.0.0.1:9"
    env = {**os.environ, "HTTP_PROXY": dead, "HTTPS_PROXY": dead, "NO_PROXY": "localhost,127.0.0.1"}
    log = folder / "access.log"
    with log.open("wb") as output:
        process = subprocess.Popen([str(exe)], env=env, stdout=output, stderr=subprocess.STDOUT)

    def statuses(request_line):
        """アプリの画面が送った依頼への返事(200 など)を、通信記録から集める"""
        text = log.read_text(encoding="utf-8", errors="replace")
        return re.findall(re.escape(f'"{request_line} HTTP/1.1" ') + r"(\d+)", text)

    try:
        address = wait_for(lambda: find_app(process), process, "アプリの画面が返ってきませんでした")
        assert status(f"http://{address}/api/submit", data=b"", method="POST")[0] == 403

        courses = wait_for(lambda: statuses("GET /api/courses"), process, "画面がコース一覧を読み込みませんでした")
        if docs:
            assert courses == ["200"], f"docs のコース一覧を読み込めませんでした: {courses}"
            course = docs / "python_basic_101"
            count = len([f for f in course.glob("*.json") if not f.stem.endswith("_template")])
            assignments = wait_for(
                lambda: (found := statuses("POST /api/assignments")) and len(found) >= count and found,
                process,
                "画面が docs の課題を読み込みませんでした",
            )
            assert assignments == ["200"] * count, f"読み込めない課題がありました: {assignments}"
        else:
            # 通信を止めているため、オンラインなら配信元からの取得に失敗する
            assert courses == ["500"], f"配信元に取りに行きませんでした: {courses}"
        time.sleep(3)
        assert process.poll() is None, "exe が途中で終了しました"
    except AssertionError:
        print(f"--- {folder.name} の記録 ---\n{log.read_text(encoding='utf-8', errors='replace')}", flush=True)
        raise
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
