"""作成した exe を起動し、画面を返すことと、合言葉のない依頼を断ることを確認する。

使い方: python tests/smoke_exe.py <exeのパス>
"""
import csv
import subprocess
import sys
import time
import urllib.error
import urllib.request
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


def main():
    process = subprocess.Popen([str(Path(sys.argv[1]).resolve())])
    try:
        deadline = time.time() + 60
        addresses = set()
        while not addresses and time.time() < deadline:
            assert process.poll() is None, "exe が起動直後に終了しました"
            time.sleep(1)
            addresses = {a for a in listening_ports(descendants(process.pid)) if a.startswith("127.0.0.1:")}
        assert addresses, "exe のサーバーが起動しませんでした"

        for address in addresses:
            code, body = status(f"http://{address}/")
            if code == 200 and b'id="app"' in body:
                break
        else:
            raise AssertionError("アプリの画面が返ってきませんでした")

        assert status(f"http://{address}/api/submit", data=b"", method="POST")[0] == 403
        time.sleep(3)
        assert process.poll() is None, "exe が途中で終了しました"
        print("OK: 画面を表示し、合言葉のない依頼を断りました")
    finally:
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)


if __name__ == "__main__":
    main()
