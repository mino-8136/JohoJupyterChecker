"""採点の結果が正しいことを確認する。"""
import json
import sys
from pathlib import Path

import nbformat
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from utils.evaluation_utils import evaluate_submission  # noqa: E402

BASE_URL = "https://mino-8136.github.io/JohoJupyterChecker/"


def grade(tmp_path, code, input="", output="", before=()):
    cells = [*before, nbformat.v4.new_markdown_cell("## 演習問題"), nbformat.v4.new_code_cell(code)]
    path = tmp_path / "answer.ipynb"
    nbformat.write(nbformat.v4.new_notebook(cells=cells), path)
    problems = [{"name": "課題1", "testCases": [{"input": input, "output": output}]}]
    return evaluate_submission(str(path), problems)


@pytest.mark.parametrize(
    "code, input, output, expected",
    [
        pytest.param("print('Hello')", "", "Hello\n", "正解", id="一致"),
        pytest.param("print('Bye')", "", "Hello\n", "不正解", id="不一致"),
        pytest.param("print('Ｈｅｌｌｏ　１')", "", "Hello 1\n", "正解", id="全角と半角の違いは無視"),
        pytest.param("print('こんにちは。')", "", "こんにちは\n", "正解", id="句読点は無視"),
        pytest.param("print(int(input('数値: ')) * 2)", "21\n", "42\n", "正解", id="inputの案内文は無視"),
        pytest.param("# 課題1", "", "Hello\n", "未回答", id="コメントだけ"),
        pytest.param("print(", "", "Hello\n", "エラー", id="文法エラー"),
        pytest.param("while True: pass", "", "Hello\n", "エラー", id="終わらない処理は3秒で打ち切る"),
    ],
)
def test_採点結果(tmp_path, code, input, output, expected):
    assert grade(tmp_path, code, input, output)[0]["results"][0]["status"] == expected


def test_演習問題より前のコードは採点しない(tmp_path):
    before = [nbformat.v4.new_code_cell("print('例題')")]
    result = grade(tmp_path, "print('答え')", output="答え\n", before=before)
    assert len(result) == 1
    assert result[0]["results"][0]["status"] == "正解"


def test_配信している課題データが正しい形になっている():
    courses = json.loads((ROOT / "docs/course_list.json").read_text(encoding="utf-8"))["courses"]
    for course in courses.values():
        for assignment in course["assignments"]:
            assert assignment["url"].startswith(BASE_URL)
            path = ROOT / "docs" / assignment["url"][len(BASE_URL):]
            data = json.loads(path.read_text(encoding="utf-8"))
            assert data["title"] and data["problems"], path
            for problem in data["problems"]:
                assert problem["points"] > 0 and problem["testCases"], (path, problem["name"])
                assert all({"input", "output"} <= case.keys() for case in problem["testCases"])
