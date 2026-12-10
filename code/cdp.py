"""Steers her invisible Edge through the DevTools connection it opens (the Chrome DevTools Protocol), with no Playwright.

Edge listens on a local port. /json lists its tabs, and each tab has a WebSocket address. She sends it JSON messages
like {"id": 1, "method": "Page.navigate", "params": {...}}, and Edge answers with the same id. Messages without an id
are events (like "the page has loaded"); they are kept while she waits for an answer, so none is missed."""

import json
import time
import urllib.request

from curl_cffi.requests import WebSocket

BIGGEST = 64 * 1024 * 1024  # the longest message from Edge, in bytes: a whole page's HTML can be long
POLL = 0.05  # seconds between looks while she waits for something to appear on a page
CONNECT = 5  # seconds to find the tab and connect to it. Right after Edge starts, its tab can take a moment to be there


class Failed(Exception):
    """Edge said no, like a page that can't be opened."""


class Page:
    """One tab of Edge."""

    def __init__(self, socket):
        self.socket = socket
        self.last = 0  # the id of the last message sent
        self.loaded_ones = []  # the loaders (one per page opened) whose HTML was read since the last goto()

    @classmethod
    def connect(cls, port):
        until = time.monotonic() + CONNECT
        while True:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=CONNECT) as answer:
                    tab = next((one for one in json.load(answer) if one.get("type") == "page"), None)
            except OSError:
                tab = None
            if tab:
                break
            if time.monotonic() > until:
                raise Failed("Edge has no open tab")
            time.sleep(POLL)
        socket = WebSocket(max_message_size=BIGGEST)
        socket.connect(tab["webSocketDebuggerUrl"], timeout=CONNECT)
        page = cls(socket)
        page.call("Page.enable")  # so it says when a page has loaded
        page.call("Page.setLifecycleEventsEnabled", {"enabled": True})  # with which page it was, see loaded()
        return page

    def receive(self, until):
        """The next message from Edge, or TimeoutError when the time is up."""
        left = until - time.monotonic()
        if left <= 0:
            raise TimeoutError
        try:
            return json.loads(self.socket.recv_str(timeout=left))
        except Exception:
            if time.monotonic() >= until:
                raise TimeoutError from None
            raise

    def call(self, method, params=None, timeout=10):
        """Send one command and wait for its answer."""
        self.last += 1
        asked = self.last
        self.socket.send_str(json.dumps({"id": asked, "method": method, "params": params or {}}))
        until = time.monotonic() + timeout
        while True:
            message = self.receive(until)
            if "id" not in message:
                self.event(message)
            elif message["id"] == asked:
                if "error" in message:
                    raise Failed(message["error"].get("message", str(message["error"])))
                return message.get("result", {})

    def event(self, message):
        """Keep the "HTML is read" events. The others aren't needed."""
        if message.get("method") == "Page.lifecycleEvent" and message["params"].get("name") == "DOMContentLoaded":
            self.loaded_ones.append(message["params"].get("loaderId"))

    def loaded(self, timeout, loader=None):
        """Wait until the page's HTML is read (DOMContentLoaded). loader: only for this page, not one that was opening before:
        Bing sends itself to a new address late, and its event came after the next page had started (10 December)."""
        until = time.monotonic() + timeout
        while not (loader in self.loaded_ones if loader else self.loaded_ones):
            message = self.receive(until)
            if "id" not in message:
                self.event(message)

    def goto(self, address, timeout):
        """Open a page and wait until its HTML is read. Failed if Edge can't open it, TimeoutError if it takes too long."""
        self.loaded_ones.clear()
        until = time.monotonic() + timeout
        opened = self.call("Page.navigate", {"url": address}, timeout)
        if opened.get("errorText"):
            raise Failed(opened["errorText"])
        self.loaded(until - time.monotonic(), opened.get("loaderId"))

    def evaluate(self, script):
        """Run JavaScript in the page and give back its result, as plain Python values."""
        answer = self.call("Runtime.evaluate", {"expression": script, "returnByValue": True})
        if "exceptionDetails" in answer:
            raise Failed(answer["exceptionDetails"].get("text", "the script failed"))
        return answer.get("result", {}).get("value")

    def wait_for(self, selector, timeout):
        """Wait until the first thing matching this CSS selector can be seen, and the page's HTML is all read. True if it
        came in time. Bing's results are there but hidden for a moment while it sends itself to a new address, and on the
        new one the first result came while the others were still loading: once she got 1 result instead of 10 (10 December)."""
        until = time.monotonic() + timeout
        check = (f"(one => document.readyState !== 'loading' && !!one && one.getClientRects().length > 0"
                 f" && getComputedStyle(one).visibility !== 'hidden')(document.querySelector({json.dumps(selector)}))")
        while True:
            try:
                if self.evaluate(check):
                    return True
            except Failed:  # the page was changing just then
                pass
            if time.monotonic() + POLL > until:
                return False
            time.sleep(POLL)

    def content(self):
        """The page's HTML as it is now."""
        return self.evaluate("document.documentElement ? document.documentElement.outerHTML : ''") or ""

    def close(self):
        try:
            self.socket.close(timeout=1)
        except Exception:
            pass
