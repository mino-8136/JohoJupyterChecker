import urllib.error
import urllib.request
from flask import Flask, request, jsonify, render_template
from pathlib import Path
import json
import os
import sys
import tempfile
import webview
import threading
from werkzeug.serving import make_server

from utils.file_utils import base_dir, docs_dir
from utils.evaluation_utils import evaluate_submission
from utils.local_api_guard import generate_token, protect_local_api

#--------------------------------------------------------------#
is_offline = False # オフラインモードの場合はTrueにする
#--------------------------------------------------------------#

app = Flask(
    __name__, 
    template_folder= base_dir() / "dist", 
    static_folder= base_dir() /  "dist/static", 
    static_url_path="/static"
)

# コース一覧を取得するAPI
@app.route('/api/courses')
def api_get_all_courses():
    if is_offline:
        # オフラインモードの場合、ローカルからコース一覧ファイルを取得する
        url = docs_dir() / "docs" / "course_list.json"
        with url.open('r', encoding='utf-8') as f:
            data = json.load(f)
            return jsonify(data)
    else: 
        # オンラインモードの場合、指定されたURLからコース一覧ファイルを取得する
        url = "https://mino-8136.github.io/JohoJupyterChecker/course_list.json"
        try:
            response = urllib.request.urlopen(url)
            data = json.loads(response.read().decode('utf-8'))
            return jsonify(data)
        except urllib.error.HTTPError as e:
            return jsonify({"error": f"HTTPError: {e.code}"}), 500


# 指定されたURL/パスから課題ファイルを1つ取得するAPI
@app.route('/api/assignments', methods=['POST'])
def api_get_all_assignments():
    if is_offline:
        # オフラインモードの場合、指定されたディレクトリ内のjsonファイルを取得
        url = docs_dir() / "docs" / request.json['url']
        with url.open('r', encoding='utf-8') as f:
            data = json.load(f)
            return jsonify(data)
    else:
        # オンラインモードの場合、指定されたURLから課題ファイルを取得する
        url = request.json['url']
        try:
            response = urllib.request.urlopen(url)
            data = json.loads(response.read().decode('utf-8'))
            return jsonify(data)
        except urllib.error.HTTPError as e:
            return jsonify({"error": f"HTTPError: {e.code}"}), 500


# 提出された課題ファイルを正誤判定して返すAPI
@app.route('/api/submit', methods=['POST'])
def submit_assignment():

    # 提出されたJupyterNotebookファイルの読み込み
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    file = request.files['file']
    
    # 一時ファイルとしてJupyterNotebookファイルを保存
    with tempfile.NamedTemporaryFile(delete=False, suffix='.ipynb') as tmp:
        file.save(tmp.name)
        notebook_path = tmp.name
        
    # 渡された課題JSONデータから問題を抽出する
    assignments = json.loads(request.form['assignments'])
    problems = assignments['problems']

    # JupyterNotebookファイルと課題データを実行して評価
    try:
        results = evaluate_submission(notebook_path, problems)
        return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        # 一時ファイルを削除
        os.remove(notebook_path)

@app.route("/")
def index():
    return render_template("index.html")

DEV_PORT = 5000
DEV_SCREEN = "http://localhost:5173"

def run_dev_server():
    # 開発用: 画面は `npm run dev` で動かし、このサーバーはAPIだけを担当する
    token = generate_token()
    protect_local_api(app, token, DEV_PORT, extra_origins=[DEV_SCREEN])
    print(f"ブラウザで開くURL: {DEV_SCREEN}/#token={token}", flush=True)
    app.run(host="127.0.0.1", port=DEV_PORT, debug=False)

def run_app():
    # 空いているポートを自動で選ぶ(同時に複数起動しても、互いに混ざらないようにするため)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    token = generate_token()
    protect_local_api(app, token, server.server_port)

    # Flaskサーバーをバックグラウンドで実行
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()

    # Pywebviewウィンドウを開く(合言葉はこの画面にだけ渡す)
    url = f"http://localhost:{server.server_port}/#token={token}"
    webview.create_window("JohoJupyterChecker", url, width=600, height=800, min_size=(500, 300))
    webview.start()
    sys.exit()

if __name__ == '__main__':
    if "--dev" in sys.argv:
        run_dev_server()
    else:
        run_app()
