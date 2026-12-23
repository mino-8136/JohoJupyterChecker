"""採点用のAPIを、このアプリ自身の画面からしか使えないようにする。

採点APIは受け取ったコードを実行するため、ブラウザで開いた別のサイトから
localhost 宛てに送られた依頼を受け付けると、任意のコードを実行されてしまう。
"""
import secrets

from flask import abort, request

TOKEN_HEADER = "X-App-Token"


def generate_token():
    """起動ごとに使い捨ての合言葉を作る(ファイルには保存しない)"""
    return secrets.token_urlsafe(32)


def protect_local_api(app, token, port, extra_origins=()):
    allowed_hosts = {f"localhost:{port}", f"127.0.0.1:{port}"}
    allowed_origins = {f"http://{host}" for host in allowed_hosts} | set(extra_origins)

    @app.before_request
    def reject_requests_from_outside():
        # 別のドメイン名を localhost に向けてアクセスする手口(DNSリバインディング)を防ぐ
        if request.host not in allowed_hosts:
            abort(403)

        if not request.path.startswith("/api/"):
            return

        # ブラウザが付ける送り元が、このアプリの画面でなければ断る
        origin = request.headers.get("Origin")
        if origin is not None and origin not in allowed_origins:
            abort(403)

        # 合言葉が一致しなければ断る
        sent_token = request.headers.get(TOKEN_HEADER, "")
        if not secrets.compare_digest(sent_token.encode(), token.encode()):
            abort(403)
