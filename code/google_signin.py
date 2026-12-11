"""Her sign-in to Google, so she can read Umar's calendar. Read only: she never asks for more.

Google's sign-in page opens in his browser. Google then sends the browser back to her own small web server on this PC
(http://127.0.0.1:<a free port>/) with a code, and she trades that code for two tokens: an access token that works for an
hour, and a refresh token that gets new access tokens. This is Google's "loopback" sign-in for desktop apps, with PKCE,
so a code someone else catches is no use to them.

The refresh token is kept in Windows' Credential Manager (vault.py), under "Chel/Google". The access token stays in
memory. Neither is ever written to a file or to her log. Her client file (google_client.json, not in git) comes from
Umar's own Google Cloud project: docs/google-calendar-setup.md says how to make it."""

import base64
import hashlib
import html
import json
import secrets
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import log
import vault

ROOT = Path(__file__).parents[1]
CLIENT = ROOT / "google_client.json"  # the client file from Google Cloud Console (not in git)
VAULT = "Chel/Google"  # the refresh token's name in Credential Manager
SCOPE = "https://www.googleapis.com/auth/calendar.readonly"
AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
REVOKE = "https://oauth2.googleapis.com/revoke"
EARLY = 60  # seconds before it ends that an access token is renewed

signing_in = threading.Lock()  # one sign-in at a time
keeping = threading.Lock()  # for the access token below
access = ""  # the access token, only in memory
expires = 0.0  # when it ends, in seconds since 1970


class SignedOut(Exception):
    """Google said the sign-in is no longer good (for example after 7 days while the app is in "Testing")."""


def client():
    """The client id and secret from the client file, or None when there is no file or it is broken."""
    try:
        keys = json.loads(CLIENT.read_text(encoding="utf-8"))["installed"]
        return {"client_id": keys["client_id"], "client_secret": keys["client_secret"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def take_client_file(path):
    """Copy the client file Umar downloaded to hers. Only a desktop app's file (with "installed" in it) is taken."""
    try:
        if not json.loads(Path(path).read_text(encoding="utf-8"))["installed"]["client_id"]:
            return False
        shutil.copyfile(path, CLIENT)
    except (OSError, ValueError, KeyError, TypeError):
        return False
    log.write("Google: the client file was taken")
    return True


def signed_in():
    """Is there a refresh token in the vault?"""
    return bool(vault.load(VAULT))


def post(url, fields):
    """Send the fields to Google and give back its answer. Errors are raised (urllib's HTTPError has Google's answer)."""
    request = urllib.request.Request(url, urllib.parse.urlencode(fields).encode())
    with urllib.request.urlopen(request, timeout=15) as answer:
        return json.load(answer)


def keep(answer, now):
    """Keep a new access token from Google's answer."""
    global access, expires
    access, expires = answer["access_token"], now + answer["expires_in"]


def sign_in(open_page=webbrowser.open, wait=300):
    """Sign in with Google in the browser. Waits until Google sends the browser back, at most wait seconds.

    Gives "" when it worked, or a short reason: "closed" (no answer in time), "denied", "no client file", "busy" (another
    sign-in is waiting), or what went wrong. It blocks: the settings page calls it in a thread."""
    if not signing_in.acquire(blocking=False):
        return "busy"
    try:
        reason = sign_in_now(open_page, wait)
    finally:
        signing_in.release()
    log.write("Google: signed in" if not reason else f"Google: no sign-in ({reason})")
    return reason


def sign_in_now(open_page, wait):
    keys = client()
    if not keys:
        return "no client file"
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    state = secrets.token_urlsafe(16)
    result = {}
    done = threading.Event()

    class Back(BaseHTTPRequestHandler):
        """Her small server: takes the one answer from Google that has a code or an error."""

        def log_message(self, *args):  # never in her log: the address has the code in it
            pass

        def do_GET(self):
            asked = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
            if "error" in asked:
                reason = "denied" if asked["error"] == "access_denied" else asked["error"][:40]
            elif "code" in asked and secrets.compare_digest(asked.get("state", ""), state):
                reason = trade(asked["code"])
            elif "code" in asked:
                return self.page("Chel couldn't sign in: this answer wasn't for her.")  # keeps waiting for the right one
            else:
                return self.page("", status=404)  # the browser asking for an icon, for example
            result["reason"] = reason
            done.set()
            self.page("Chel is signed in. You can close this tab." if not reason else f"Chel couldn't sign in: {reason}.")

        def page(self, text, status=200):
            body = f"<!DOCTYPE html><meta charset='utf-8'><title>Chel</title><p>{html.escape(text, quote=False)}</p>".encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def trade(code):
        """Swap Google's code for the tokens and keep them. Gives "" or what went wrong."""
        try:
            answer = post(TOKEN, {"code": code, "client_id": keys["client_id"], "client_secret": keys["client_secret"],
                                  "redirect_uri": redirect, "grant_type": "authorization_code", "code_verifier": verifier})
            refresh = answer["refresh_token"]
            with keeping:
                keep(answer, time.time())
        except (OSError, ValueError, KeyError, TypeError):
            return "no answer from Google"
        vault.save(VAULT, refresh)
        return ""

    server = HTTPServer(("127.0.0.1", 0), Back)
    try:
        redirect = f"http://127.0.0.1:{server.server_port}/"
        threading.Thread(target=server.serve_forever, args=(0.1,), daemon=True).start()
        open_page(AUTH + "?" + urllib.parse.urlencode({
            "client_id": keys["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
            "code_challenge": challenge, "code_challenge_method": "S256", "state": state, "access_type": "offline",
            "prompt": "consent"}))
        done.wait(wait)
    finally:
        server.shutdown()
        server.server_close()
    return result.get("reason", "closed")


def token(now):
    """A good access token, renewed when it ends within a minute. "" when she isn't signed in.

    Raises SignedOut when Google says the sign-in is no longer good (it is forgotten first). Other problems, like no
    internet, are raised as OSError for the caller."""
    global access
    with keeping:
        refresh = vault.load(VAULT)
        if not refresh:
            access = ""
            return ""
        if access and now < expires - EARLY:
            return access
        keys = client()
        if not keys:
            return ""
        try:
            keep(post(TOKEN, {"client_id": keys["client_id"], "client_secret": keys["client_secret"],
                              "refresh_token": refresh, "grant_type": "refresh_token"}), now)
        except urllib.error.HTTPError as error:
            try:
                said = json.load(error).get("error")
            except (OSError, ValueError, AttributeError):
                said = None
            if said != "invalid_grant":
                raise
            vault.forget(VAULT)
            access = ""
            log.write("Google: the sign-in is no longer good. Sign in again.")
            raise SignedOut() from None
        return access


def sign_out():
    """Ask Google to end the sign-in (if it can't be reached, never mind), and forget it here."""
    global access
    with keeping:  # forgotten here at once; Google is told afterwards, so a slow network holds nobody up
        refresh = vault.load(VAULT)
        vault.forget(VAULT)
        access = ""
    if refresh:
        try:
            post(REVOKE, {"token": refresh})
        except (OSError, ValueError):
            pass
    log.write("Google: signed out")
