import sys
from pathlib import Path
import json


# exe として起動しているか(python コマンドで起動した開発時は False)
def is_frozen():
    return hasattr(sys, "_MEIPASS")


# 実行ファイルの基点ディレクトリを取得
def base_dir():
    if is_frozen():
        # 実行ファイルで起動した場合、展開先ディレクトリを基点とする。
        return Path(sys._MEIPASS)
    else:
        # python コマンドで起動した場合、プロジェクトディレクトリを基点とする。(開発時)
        return Path(".")


# オフラインで使う課題フォルダ(docs)の場所を取得
def docs_dir():
    if is_frozen():
        # 実行ファイルで起動した場合、exe と同じ場所の docs を使う。
        return Path(sys.executable).parent / "docs"
    else:
        # python コマンドで起動した場合、プロジェクトの docs を使う。(開発時)
        return Path("docs")


# オフラインで動かすかどうかを決める
def use_offline(argv):
    if is_frozen():
        # exe では、隣に docs フォルダがあればオフラインにする。
        return docs_dir().is_dir()
    else:
        # 開発時はプロジェクトに必ず docs があるため、--offline の指定で決める。
        return "--offline" in argv


# docs フォルダ内の課題ファイルを {"コース名/ファイル名": パス} の形で集める
def find_assignment_files(docs):
    root = docs.resolve()
    files = {}
    if not root.is_dir():
        return files
    for course in sorted(root.iterdir()):
        if not course.is_dir():
            continue
        for path in sorted(course.iterdir()):
            if path.suffix.lower() != ".json" or not path.is_file():
                continue
            # 書きかけのひな形は、課題として表示しない
            if path.stem.endswith("_template"):
                continue
            # ショートカット(リンク)で docs の外を指しているものは使わない
            if not path.resolve().is_relative_to(root):
                continue
            files[f"{course.name}/{path.name}"] = path
    return files


# フォルダ構成から、オンラインの course_list.json と同じ形のコース一覧を作る
def generate_course_structure(docs):
    courses = {}
    for url, path in find_assignment_files(docs).items():
        course = courses.setdefault(path.parent.name, {"assignments": []})
        course["assignments"].append({"filename": path.name, "url": url})
    return {"courses": courses}


# 課題ファイルを1つ読み込む。一覧にないもの(docs の外など)は FileNotFoundError にする
def load_assignment(docs, url):
    path = find_assignment_files(docs).get(url) if isinstance(url, str) else None
    if path is None:
        raise FileNotFoundError(url)
    # メモ帳などで付くことがある BOM も受け付ける
    return json.loads(path.read_text(encoding="utf-8-sig"))
