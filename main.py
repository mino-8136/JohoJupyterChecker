import urllib.error
import urllib.request
from flask import Flask, request, jsonify, render_template
import json
import os
import sys
import tempfile
import webview
import threading
from werkzeug.serving import make_server

from utils.file_utils import base_dir, docs_dir, generate_course_structure, load_assignment, use_offline
from utils.evaluation_utils import evaluate_submission
from utils.local_api_guard import generate_token, protect_local_api

#--------------------------------------------------------------#
# オフラインかどうかは起動時に自動で決まる
#   exe    : 同じ場所に docs フォルダがあればオフライン、なければオンライン
#   開発時 : `--offline` を付けて起動するとオフライン、付けなければオンライン
is_offline = use_offline(sys.argv)

# オンラインで使うコース一覧の配信元
online_course_list_url = "https://mino-8136.github.io/JohoJupyterChecker/course_list.json"
#--------------------------------------------------------------#

app = Flask(
    __name__, 
    template_folder= base_dir() / "dist", 
    static_folder= base_dir() /  "dist/static", 
    static_url_path="/static"
)

# オンラインとオフラインのどちらで動いているかを返すAPI
@app.route('/api/mode')
def api_get_mode():
    return jsonify({"mode": "offline" if is_offline else "online"})


# コース一覧を取得するAPI
@app.route('/api/courses')
def api_get_all_courses():
    if is_offline:
        # オフラインモードの場合、docs フォルダの構成からコース一覧を作る
        return jsonify(generate_course_structure(docs_dir()))
    else: 
        # オンラインモードの場合、指定されたURLからコース一覧ファイルを取得する
        try:
            response = urllib.request.urlopen(online_course_list_url)
            data = json.loads(response.read().decode('utf-8'))
            return jsonify(data)
        except urllib.error.HTTPError as e:
            return jsonify({"error": f"HTTPError: {e.code}"}), 500


# 指定されたURL/パスから課題ファイルを1つ取得するAPI
@app.route('/api/assignments', methods=['POST'])
def api_get_all_assignments():
    if is_offline:
        # オフラインモードの場合、docs フォルダ内のjsonファイルを取得(一覧にないものは断る)
        try:
            return jsonify(load_assignment(docs_dir(), request.json['url']))
        except FileNotFoundError:
            return jsonify({"error": "課題ファイルが見つかりません"}), 404
        except ValueError as e:
            return jsonify({"error": f"課題ファイルの形式が正しくありません: {e}"}), 500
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
    print(f"動作モード: {'オフライン' if is_offline else 'オンライン'}", flush=True)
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
