"""Checks the vault and the Google sign-in against a fake Google: a small web server on this PC. Never the real Google,
never the real "Chel/Google" entry: the test uses "Chel/Google-test" and deletes it at the end.

Run: .venv/Scripts/python.exe tests/test_google_signin.py"""

import base64
import hashlib
import io
import json
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import google_signin  # noqa: E402
import log  # noqa: E402
import vault  # noqa: E402

TEST = "Chel/Google-test"
FOLDER = Path(tempfile.mkdtemp(prefix="chel-google-"))
log.file = io.StringIO()


def log_text():
    return log.file.getvalue()


class Fake:
    deny = False
    wrong_state = False
    refresh_fails = False


fake = Fake()
seen = {"challenge": "", "challenge_ok": False, "scope": "", "access_type": "", "revoked": "", "grants": []}


class Google(BaseHTTPRequestHandler):
    def log_message(self, *args):  # quiet
        pass

    def answer(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        asked = dict(urllib.parse.parse_qsl(url.query))
        assert url.path == "/auth", url.path
        seen.update(challenge=asked["code_challenge"], scope=asked["scope"], access_type=asked["access_type"])
        assert asked["code_challenge_method"] == "S256" and asked["response_type"] == "code"
        assert asked["client_id"] == "id1" and asked["prompt"] == "consent"
        state = "not-hers" if fake.wrong_state else asked["state"]
        back = {"error": "access_denied"} if fake.deny else {"code": "c1", "state": state}
        self.send_response(302)
        self.send_header("Location", asked["redirect_uri"] + "?" + urllib.parse.urlencode(back))
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        sent = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
        if self.path == "/revoke":
            seen["revoked"] = sent.get("token", "")
            return self.answer(200, {})
        assert self.path == "/token", self.path
        assert sent["client_id"] == "id1" and sent["client_secret"] == "secret1"
        seen["grants"].append(sent["grant_type"])
        if sent["grant_type"] == "authorization_code":
            made = base64.urlsafe_b64encode(hashlib.sha256(sent["code_verifier"].encode()).digest()).decode().rstrip("=")
            seen["challenge_ok"] = made == seen["challenge"] and sent["code"] == "c1"
            return self.answer(200, {"access_token": "a1", "expires_in": 3600, "refresh_token": "r1"})
        assert sent["grant_type"] == "refresh_token" and sent["refresh_token"] == "r1"
        if fake.refresh_fails:
            return self.answer(400, {"error": "invalid_grant"})
        return self.answer(200, {"access_token": "a2", "expires_in": 3600})


server = HTTPServer(("127.0.0.1", 0), Google)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
pages = []  # what her page said in the browser


def browser(url):
    """What the browser does: opens the page, follows Google's redirect to her small server."""
    with urllib.request.urlopen(url, timeout=10) as answer:
        pages.append(answer.read().decode())


try:
    google_signin.VAULT = TEST
    google_signin.CLIENT = FOLDER / "google_client.json"
    google_signin.AUTH, google_signin.TOKEN, google_signin.REVOKE = base + "/auth", base + "/token", base + "/revoke"
    vault.forget(TEST)

    # The client file: Google's own shape, checked before it is copied.
    bad_json = FOLDER / "bad.json"
    bad_json.write_text('{"web": {"client_id": "x"}}', encoding="utf-8")
    broken = FOLDER / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    good_json = FOLDER / "client_secret_123.json"
    good_json.write_text(json.dumps({"installed": {"client_id": "id1", "client_secret": "secret1"}}), encoding="utf-8")
    assert google_signin.client() is None
    assert google_signin.sign_in(open_page=browser) == "no client file"
    assert google_signin.take_client_file(bad_json) is False and not google_signin.CLIENT.exists()
    assert google_signin.take_client_file(broken) is False and not google_signin.CLIENT.exists()
    assert google_signin.take_client_file(FOLDER / "missing.json") is False
    assert google_signin.take_client_file(good_json) is True
    assert google_signin.client() == {"client_id": "id1", "client_secret": "secret1"}

    # The vault on its own.
    assert vault.load(TEST) == ""
    vault.save(TEST, "zwölf ✓")
    assert vault.load(TEST) == "zwölf ✓"
    vault.forget(TEST)
    assert vault.load(TEST) == ""
    vault.forget(TEST)  # forgetting what isn't there is fine
    assert not google_signin.signed_in()
    assert google_signin.token(time.time()) == ""

    # A wrong state in the redirect is refused: she waits it out and stores nothing.
    fake.wrong_state = True
    assert google_signin.sign_in(open_page=browser, wait=1) == "closed"
    assert not google_signin.signed_in() and vault.load(TEST) == "" and seen["grants"] == []
    assert "Chel couldn't sign in" in pages[-1], pages[-1]
    fake.wrong_state = False

    # Signing in.
    now = time.time()
    assert google_signin.sign_in(open_page=browser) == "" and google_signin.signed_in()
    assert vault.load(TEST) == "r1"
    assert "Chel is signed in. You can close this tab." in pages[-1], pages[-1]
    assert seen["challenge_ok"] and seen["scope"] == google_signin.SCOPE and seen["access_type"] == "offline"
    assert google_signin.SCOPE == "https://www.googleapis.com/auth/calendar.readonly"
    assert google_signin.token(now) == "a1" and google_signin.token(now + 3590) == "a2"  # refreshed near expiry
    assert seen["grants"] == ["authorization_code", "refresh_token"], seen["grants"]
    assert google_signin.token(now + 3600) == "a2" and len(seen["grants"]) == 2  # still good: no new refresh

    # Denied on Google's page.
    fake.deny = True
    assert google_signin.sign_in(open_page=browser) == "denied"
    assert "Chel couldn't sign in: denied." in pages[-1], pages[-1]
    fake.deny = False
    assert vault.load(TEST) == "r1"  # the old sign-in stays

    # The tab was closed: she gives up after the wait.
    started = time.monotonic()
    assert google_signin.sign_in(open_page=lambda url: None, wait=1) == "closed"
    assert time.monotonic() - started < 5

    # A second sign-in while one waits: "busy" at once.
    results = []
    waiting = threading.Thread(target=lambda: results.append(google_signin.sign_in(open_page=lambda url: None, wait=2)))
    waiting.start()
    time.sleep(0.3)
    started = time.monotonic()
    assert google_signin.sign_in(open_page=browser) == "busy"
    assert time.monotonic() - started < 0.5
    waiting.join()
    assert results == ["closed"], results

    # Google says the sign-in is no longer good: she forgets it.
    fake.refresh_fails = True
    try:
        google_signin.token(now + 99999)
        assert False, "SignedOut expected"
    except google_signin.SignedOut:
        assert not google_signin.signed_in() and vault.load(TEST) == ""
    assert google_signin.token(now + 99999) == ""  # signed out now: nothing, no error
    fake.refresh_fails = False

    # Signing out revokes at Google and forgets everything.
    assert google_signin.sign_in(open_page=browser) == ""
    assert google_signin.token(now) == "a1"
    google_signin.sign_out()
    assert seen["revoked"] == "r1"
    assert vault.load(TEST) == "" and not google_signin.signed_in() and google_signin.token(now) == ""
    google_signin.REVOKE = "http://127.0.0.1:1/revoke"  # Google can't be reached: signing out still works
    vault.save(TEST, "r1")
    google_signin.sign_out()
    assert vault.load(TEST) == ""

    # Her sign-in never reaches her log.
    text = log_text()
    assert text, "nothing was logged"
    for secret in ("r1", "a1", "a2", "c1", "secret1"):
        assert secret not in text, (secret, text)
finally:
    vault.forget(TEST)
    server.shutdown()

assert vault.load(TEST) == ""
print("google signin: all good")
