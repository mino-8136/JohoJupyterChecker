# JohoJupyterChecker

学生が作成したJupyterNotebook内の課題を自動評価するためのソフトウェア

<img src="https://github.com/user-attachments/assets/fda1b0e8-23b8-495f-96e1-03703a6ef6c5" width="300" />

- assignment … 学生が編集するipynbファイルや、各課題のこと
- checker(チェッカー) … テストケースが記述されたjsonファイル(バックエンド側での呼び方)
- course(コース) … 各assignment/checkerがまとめられたフォルダ

## 課題の読み込み元(オンラインとオフライン)

exeは1種類だけです。起動したときに、exeと同じ場所に`docs`フォルダがあるかどうかで、課題の読み込み元が自動で決まります。

| exeと同じ場所 | 動作 | 使われる課題 | ネット接続 |
| --- | --- | --- | --- |
| `docs`フォルダがない | オンライン | このリポジトリで配信している課題 | 必要 |
| `docs`フォルダがある | オフライン | `docs`フォルダの中の課題 | 不要 |

- どちらで動いているかは、画面上部のタイトルの下に表示されます。
- `docs`フォルダを置いたり外したりしたときは、アプリを開き直してください。
- 自分で作った課題を使う方法は「課題の追加方法」を参照してください。

## 問題評価の仕様

### 評価の制限事項

- 出力は日本語も含めて一致する必要があります。
- 実行時の時間制限は3秒となっています。
- コードセルは空欄のものは無視されます。
- 評価時に出力は以下の形式に揃えられます。
  - 全角と半角の区別を統一する
  - 大文字と小文字を統一する
  - スペースはすべて除去する
  - 日本語の句読点は無視する

### 非対応の問題形式

- 1つの問題に対して複数のコードセルを使用する問題
- 1つの問題に対して複数の正解が考えられる問題
- 数値の誤差を加味する問題
- 乱数を用いた問題

## 教員向け

### 授業利用時の手順

1. 公式サイトからPythonをインストールします。
   - インストール時には「Use admin prilileges when installing py.exe」にチェックを入れてください。
   - Microsoft Store版だとうまく動かない可能性があります。
2. 公式サイトからVisual Studio Codeをインストールします。
   - インストールは初期設定のままでOKです。
   - Visual Studio Codeが起動しない場合、後述の「エラー対応」を参照してください。
3. Visual Studio Codeに以下の拡張機能をインストールします。
   - Japanese Language Pack for Visual Studio Code
   - Python
   - Jupyter
4. ipynbファイルからPythonを実行するとき、ipykernelのインストールを求められるのでインストールしてください

### エラー対応

- Visual Studio Codeが実行できない場合、ユーザー名に全角スペースが含まれるケースが多いです。
  - 別途ローカルアカウントの作成を行わせるか、コンピュータ室のPCから実行してください。
- 実行結果が全て「Python」になる場合、py.exeのインストールができていません。
  - Pythonのインストーラーから、「Modify」から「py launcher」で瞬時に追加できます。
- Windows Defenderに削除される場合、別途Windows セキュリティの削除対象から外す必要があります。
  - Windows セキュリティ → ウイルスと脅威の防止 → 現在の脅威 → 保護の履歴 → それらしい項目名の「操作」→ 「許可」
  - exe化に使っているpyinstallerが誤検知の対象となっている可能性が高いです。

### コピーされる結果の詳細

- 課題のタイトル、学生番号、得点のデータが平文の**json形式**でクリップボードにコピーされます。
- AESでの暗号化データ(`encryptedData`)には、上記のデータに加えて、問題データをもとにしたhash値(6文字)が入っています。
  - 暗号化/復号キーは「src -> components -> StudentScore.vue」で設定した`encryptionKey`の値です。
  - データを書き換えて提出した場合の不正は暗号化データと照合して検知できます。
  - チェッカーファイルの`problems`(問題文・配点・テストケース)を書き換えて判定した場合は、hash値が変わります。
  - hash値は採点前の問題データから計算するため、同じチェッカーファイルなら、得点や採点の回数に関係なく同じ値になります。
  - 正しいhash値は、配布前のチェッカーファイルを使って教員が結果をコピーし、復号すると確認できます。提出されたデータのhash値と見比べてください。
  - 最初に入っている暗号化キーは、公開されているコードで誰でも見られます。授業で使うときは、自分で決めたキーに変えたexeを作って配布することを推奨します(手順は「JohoJupyterChecker自体のカスタマイズ」を参照)。
  - 自分のキーに変えても、キーはexeの中に入っています。気軽な書き換えに気づくためのもので、exeの中身まで調べた人による偽造は防げません。
- 以下のようなサイトで復号が可能です
  - https://develop.tools/encrypt-decrypt/

### 利用の制限

- ある程度パソコン操作に習熟してきた頃からの利用を推奨します。
- 学年組番号の入力欄では0000~9999の数値に制限しています。
- 課題ファイルは「.ipynbファイルを採点する」ボタンの上に直接D&Dして判定できます。

## 課題の追加方法

### 課題ファイルの追加方法(オフライン)

- アプリケーションと同じ場所に`docs`フォルダを作り、その中にコースのフォルダを置いてください。

```
JohoJupyterChecker.exe
docs/
└── sample_course/ (名前自由)
│   ├── checker01.json (名前自由)
│   └── checker02.json
└── sample_course2/
    ├── checker_01.json
    └── checker_02.json

```

- フォルダ名がコース名として、画面右上の「コース選択」に表示されます。コース一覧のファイル(course_list.json)を作る必要はありません。
- `docs`のすぐ下に置いたファイルと、コースのフォルダの中にさらに作ったフォルダは読み込まれません。
- 名前が`_template.json`で終わるファイルは、ひな形とみなして表示しません。
- 形式が正しくないファイルがあると、画面にファイル名が表示されます。

### 課題用のipynbファイルの形式

- Markdownセルで「## 演習問題」というセル以降の課題が評価されるようになっているので、ipynbファイルにはその1行が必要です。
  - 演習の説明を載せる場合は、「## 演習問題」のMarkdownセルより前に書いてください。
- 空欄のコードセルは無視されてしまうので、課題を提示する際は「# 課題4」のようにコメントを書いておくことを推奨します。

### チェッカー用のjsonファイルの形式
```
{
  "id": "①ここにコース内での番号を書きます",
  "title": "②アプリケーション上に表示されるタイトルを書きます",
  "description": "③ここに課題全体の簡単な説明文を書きます",
  "problems": [
    {
      "name": "④課題を識別する名前を書きます",
      "description": "⑤課題の要点を書きます"
      "points": ⑥得点を設定します,
      "testCases": [
        {
          "input": "⑦入力を書きます。\nで複数インプットに対応します。末尾に\nが必要です。",
          "output": "⑧その入力に対する想定解を書きます。末尾に\nが必要です。"
        },
        {
          "input": "入力例2,3,4...と増やすことができます。",
          "output": "入力例・出力例が1つで十分な場合は、testCasesの中身は1セットで構いません。"
        }
      ],
    }
  ]
}
```

### 効率的な課題制作の手順の例

1. 問題案を作成し、VSCodeのJupyter Notebookファイルに書き写す(ChatGPT等を活用)
2. 各問題の解答プログラムをVSCodeのJupyter Notebook形式で作成する(ChatGPT等を活用)
3. ChatGPT-4oなどにあらかじめ以下のような命令を入力しておく
   ```
    {
      "id": "2",
      "title": "②文字列の操作",
      "description": "Pythonの文字列操作を学びます。",
      "problems": [
        {
          "name": "課題1",
          "description": "与えられた文字列を逆順に表示するプログラムを作成してください。"
          "points": 100,
          "testCases": [
            {
              "input": "Hello World\n",
              "output": "dlroW olleH\n"
            },
            {
              "input": "Python\n",
              "output": "nohtyP\n"
            }
          ],
        }
      ]
    }

    以上の形式に従って、次から送信するドキュメントの演習問題を書き換えてください。
    ただし、inputがある問題は５つのテストケースを書いてください。

    それでは開始します。
   ```
4. VScodeのJupyter上での「エクスポート」 → 「Pythonスクリプト」を選択する
5. 先ほどのChatGPT等のチャット後、エクスポートしたPythonスクリプトを貼り付ける
6. テストケースが出力されるので、checkerXX.jsonに貼り付けてJohoJupyterCheckerに登録
   - 正しいjson形式であることを以下のようなvalidatorサイトで確認しておくと確実？
   - https://jsonformatter.curiousconcept.com/
7. JohoJupyterCheckerで正しいJupyter Notebookファイルを判定し、テストケース側が間違っている部分を修正する
8. 完成後に生徒に配布



## JohoJupyterChecker自体のカスタマイズ

- 自分でアプリケーションを変更して実行ファイル化するためには、下記の「開発要件」を参考に「Python」と「Node.js」のインストールしてください。
  - それらのインストールが終了後、当プロジェクト全体をダウンロードして編集を行ってください。
- 自分で作った課題を使うだけなら、カスタマイズは不要です。exeと同じ場所に`docs`フォルダを置いてください。
- オンラインの課題配信元を変更するには、「main.py」で「`online_course_list_url`」のパスを変更してください。
  - course_list.jsonの形式は、後述の注釈を参考にしてください。
- 提出されたJSONデータに不正が生じないように、「src -> components -> StudentScore.vue の `encryptionKey`」に、自分で決めた暗号化キーを記述してから配布することを推奨します。
  - 最初に入っているキーは見本です。変えたキーは公開せず、復号するときのために控えておいてください。
  - 課題タイトル・ID4桁・得点・チェッカーのハッシュ値が暗号化されています。
- 上記の手順が完了したら、下記の「授業者向けのアプリ化手順」を全て実行してください。

### course_list.jsonの形式(オンラインのみ)

```
{
  "courses": {
    "ここにコース名を書きます": {
      "assignments": [
        {
          "filename": "課題のjsonファイルの名前を書きます",
          "url": "課題のjsonファイルを配信しているURLを書きます"
        }
      ]
    },
    "python_basic_101": {
      "assignments": [
        {
          "filename": "assignment01.json",
          "url": "https://mino-8136.github.io/JohoJupyterChecker/python_basic_101/assignment01.json"
        },
        {
          "filename": "assignment02.json",
          "url": "https://mino-8136.github.io/JohoJupyterChecker/python_basic_101/assignment02.json"
        }
      ]
    }
  }
}
```

## 備考 & TODO

- 私の授業時では以下のように利用しました。
  - 各assignmentは「60%」を目指す。
  - 席の移動を自由とする。協力して解くことを推奨。

- 付属のPython_Basic_101の問題のうち、以下の問題は注意が必要です
  - assignment02-課題11は累算代入を使わずとも解けてしまう
  - assignment03-課題3の「倍数の判定」はヒントを与える必要がある
  - assignment05-課題5の「総和」のころには累算代入を忘れている
  - assignment06-課題2のinput命令を出すのが早すぎたため混乱が生じる。全体的に難易度が高い

- このソフトウェアおよび問題は、教育機関または個人での利用であれば制限はありません。それ以外についてはGitHubなどで連絡をお願いします。

## 開発者向け

### 開発要件

- Python 3.12
- Node.js 24
- 使用する部品の一覧: JavaScript は `package.json`、Python は `requirements.txt`(アプリ用)と `requirements-dev.txt`(開発用)
- 画面とPythonは、PC内だけで使うサーバーを通してやり取りする
  - 他のサイトから悪用されないように、起動ごとに変わる合言葉がないと採点できない仕組みになっている

### Projectの初回起動と仮想環境の用意

```sh
npm install
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

### Python経由でのテスト起動

```sh
npm run build
py main.py            # オンライン
py main.py --offline  # オフライン(このリポジトリのdocsフォルダを使う)
```

リポジトリには必ず`docs`フォルダがあるため、開発時はフォルダの有無ではなく`--offline`を付けるかどうかで決まります。

### ブラウザでの開発用の起動

ターミナルを2つ開き、それぞれで次を実行します。

```sh
npm run dev
```

```sh
py main.py --dev
```

オフラインの動作を確認するときは、`py main.py --dev --offline`にします。

2つ目のターミナルに表示されたURLをブラウザで開きます。URLには合言葉が含まれるため、`http://localhost:5173` だけを開いても採点はできません。

### 自動テスト

採点・外部からのアクセス拒否・画面の動作を確認します。PRを作るとGitHub Actionsでも自動で実行されます。

```sh
npx playwright install chromium  # 初回のみ
npm run build
pytest
npm run test:e2e
```

### アプリケーションのビルド

```sh
.venv\Scripts\activate
npm run build
pyinstaller JohoJupyterChecker.spec --distpath application --clean --noconfirm
```

### 授業者向けのアプリ化手順(初回のみ)

```sh
npm install
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
npm run build
pyinstaller JohoJupyterChecker.spec --distpath application --clean --noconfirm
```

### 授業者向けのアプリ化手順(2回目以降)

```sh
.venv\Scripts\activate
npm run build
pyinstaller JohoJupyterChecker.spec --distpath application --clean --noconfirm
```
