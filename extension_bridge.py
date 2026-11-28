#!/usr/bin/env python3
"""
extension_bridge.py
===================
Zero-dependency, high-reliability HTTP bridge between the Chrome Extension
(Auto-Assignment Kaggle Bridge) and the local Python automation suite.

Enables authentic Kaggle tab capture, real-time DOM profile inspection,
and tab navigation directly through the user's active Chrome browser session.
"""

import os
import sys
import time
import json
import base64
import uuid
import queue
import logging
import argparse
import threading
from typing import Optional, List, Dict, Any
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ExtensionBridge")


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class BridgeState:
    """Thread-safe state shared between HTTP handler and Python client."""
    def __init__(self):
        self.lock = threading.Lock()
        self.command_queue: queue.Queue = queue.Queue()
        self.pending_responses: Dict[str, Dict[str, Any]] = {}
        self.response_events: Dict[str, threading.Event] = {}
        self.last_heartbeat_time: float = 0.0
        self.cached_tabs: List[Dict[str, Any]] = []
        self.extension_version: str = "Unknown"
        self.detected_user: Dict[str, Any] = {}
        self.user_links: Dict[str, str] = {}

    def update_heartbeat(self, data: Dict[str, Any]):
        with self.lock:
            self.last_heartbeat_time = time.time()
            self.cached_tabs = data.get("tabs", [])
            self.extension_version = data.get("extensionVersion", "1.0.0")
            if data.get("user") and isinstance(data["user"], dict) and data["user"].get("username"):
                raw_u = str(data["user"]["username"]).strip().replace("code/", "").split("/")[0].strip()
                system_slugs = {
                    'code', 'kernels', 'competitions', 'datasets', 'learn', 'discussions',
                    'models', 'benchmarks', 'community', 'rankings', 'account', 'signin',
                    'login', 'register', 'terms', 'privacy', 'docs', 'search', 'work', 'me', 'new', 'active_kaggle_user', 'saptarsi'
                }
                if raw_u and raw_u.lower() not in system_slugs:
                    disp = data["user"].get("displayName") or raw_u
                    if "/" in disp or disp.startswith("code"):
                        disp = raw_u
                    self.detected_user = {
                        "username": raw_u,
                        "displayName": disp,
                        "isLoggedIn": True,
                        "source": "heartbeat"
                    }

    def is_connected(self, max_silence_sec: float = 6.0) -> bool:
        with self.lock:
            return (time.time() - self.last_heartbeat_time) <= max_silence_sec

    def get_tabs(self) -> List[Dict[str, Any]]:
        with self.lock:
            return list(self.cached_tabs)


# Global state singleton for the server
_bridge_state = BridgeState()


class SafeThreadingHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer that handles client socket aborts and disconnects cleanly."""
    daemon_threads = True

    def handle_error(self, request, client_address):
        exc_type, exc_val, _ = sys.exc_info()
        if exc_val and isinstance(exc_val, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError)):
            return
        super().handle_error(request, client_address)


class BridgeRequestHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler providing REST endpoints for the Chrome Extension."""

    def log_message(self, format, *args):
        # Silence default HTTP access logs to keep terminal output clean
        pass

    def handle(self):
        try:
            super().handle()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError):
            pass

    def finish(self):
        try:
            super().finish()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError):
            pass

    def _send_cors_headers(self, status_code: int = 200, content_type: str = "application/json"):
        try:
            self.send_response(status_code)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Requested-With")
            self.send_header("Content-Type", content_type)
            self.end_headers()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError):
            pass

    def _write_json(self, data: Any):
        try:
            self.wfile.write(json.dumps(data).encode("utf-8"))
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError):
            pass

    def do_OPTIONS(self):
        self._send_cors_headers(204)

    def do_GET(self):
        try:
            url_path = self.path.split("?")[0]

            if url_path in ("/health", "/status"):
                is_conn = _bridge_state.is_connected()
                tabs = _bridge_state.get_tabs()
                payload = {
                    "status": "ok",
                    "connected": is_conn,
                    "tabs_count": len(tabs),
                    "extension_version": _bridge_state.extension_version,
                    "timestamp": time.time()
                }
                self._send_cors_headers(200)
                self._write_json(payload)

            elif url_path == "/tabs":
                tabs = _bridge_state.get_tabs()
                self._send_cors_headers(200)
                self._write_json({"tabs": tabs})

            elif url_path == "/links":
                with _bridge_state.lock:
                    cur_links = dict(_bridge_state.user_links)
                self._send_cors_headers(200)
                self._write_json({"links": cur_links})

            elif url_path == "/poll":
                # Chrome extension background worker polls this endpoint for pending tasks
                with _bridge_state.lock:
                    _bridge_state.last_heartbeat_time = time.time()
                try:
                    task = _bridge_state.command_queue.get(block=False)
                except queue.Empty:
                    task = {"command": "IDLE"}

                self._send_cors_headers(200)
                self._write_json(task)

            else:
                self._send_cors_headers(404)
                self._write_json({"error": f"Endpoint {url_path} not found"})
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError):
            pass

    def do_POST(self):
        try:
            url_path = self.path.split("?")[0]
            content_length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(content_length)

            try:
                body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
            except Exception:
                body = {}

            if url_path == "/heartbeat":
                _bridge_state.update_heartbeat(body)
                self._send_cors_headers(200)
                self._write_json({"acknowledged": True})

            elif url_path == "/links":
                links_data = body.get("links") if "links" in body else body
                if isinstance(links_data, dict):
                    with _bridge_state.lock:
                        _bridge_state.user_links.update(links_data)
                    logger.info(f"Received updated public Kaggle links from Chrome: {_bridge_state.user_links}")
                self._send_cors_headers(200)
                self._write_json({"acknowledged": True, "count": len(_bridge_state.user_links)})

            elif url_path == "/user":
                user_data = body.get("user") if "user" in body else body
                raw_u = str(user_data.get("username", "")).strip().replace("code/", "").split("/")[0].strip()
                system_slugs = {
                    'code', 'kernels', 'competitions', 'datasets', 'learn', 'discussions',
                    'models', 'benchmarks', 'community', 'rankings', 'account', 'signin',
                    'login', 'register', 'terms', 'privacy', 'docs', 'search', 'work', 'me', 'new', 'active_kaggle_user', 'saptarsi'
                }
                if raw_u and raw_u.lower() not in system_slugs:
                    disp = user_data.get("displayName") or raw_u
                    if "/" in disp or disp.startswith("code"):
                        disp = raw_u
                    with _bridge_state.lock:
                        _bridge_state.detected_user = {
                            "username": raw_u,
                            "displayName": disp,
                            "isLoggedIn": True,
                            "source": "direct_extension_push"
                        }
                    logger.info(f"Direct user push from Chrome Extension: @{raw_u} ({disp})")

                self._send_cors_headers(200)
                with _bridge_state.lock:
                    cur_user = dict(_bridge_state.detected_user)
                self._write_json({"acknowledged": True, "user": cur_user})

            elif url_path == "/response":
                cmd_id = body.get("id")
                if cmd_id:
                    with _bridge_state.lock:
                        _bridge_state.pending_responses[cmd_id] = body
                        event = _bridge_state.response_events.get(cmd_id)
                        if event:
                            event.set()

                self._send_cors_headers(200)
                self._write_json({"received": True})

            else:
                self._send_cors_headers(404)
                self._write_json({"error": f"Endpoint {url_path} not found"})
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError):
            pass


class ExtensionBridge:
    """High-level client interface used by run_automation.py and python test scripts."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8765):
        self.host = host
        self.port = port
        self.server: Optional[ThreadingHTTPServer] = None
        self.server_thread: Optional[threading.Thread] = None
        self._automation_tab_id: Optional[int] = None

    def start(self):
        """Start the background HTTP server thread."""
        if self.server is not None:
            return

        try:
            self.server = SafeThreadingHTTPServer((self.host, self.port), BridgeRequestHandler)
            self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.server_thread.start()
            logger.info(f"Extension Bridge server running on http://{self.host}:{self.port}")
        except OSError as e:
            logger.warning(f"Port {self.port} may already be in use ({e}). Checking existing server...")

    def stop(self):
        """Shut down the HTTP server."""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
            logger.info("Extension Bridge server stopped.")

    def is_connected(self, timeout_check: float = 6.0) -> bool:
        """Check if Chrome extension has sent a recent heartbeat."""
        return _bridge_state.is_connected(timeout_check)

    def wait_for_connection(self, timeout_sec: float = 10.0) -> bool:
        """Wait until the extension is connected or timeout expires."""
        start_t = time.time()
        while time.time() - start_t < timeout_sec:
            if self.is_connected():
                return True
            time.sleep(0.5)
        return False

    def list_kaggle_tabs(self) -> List[Dict[str, Any]]:
        """Return the current list of Kaggle tabs in Chrome."""
        return _bridge_state.get_tabs()

    def send_command(self, command: str, params: Optional[Dict[str, Any]] = None, timeout: float = 25.0) -> Dict[str, Any]:
        """Dispatch a command to the Chrome extension and wait synchronously for the response."""
        cmd_id = str(uuid.uuid4())
        event = threading.Event()

        with _bridge_state.lock:
            _bridge_state.response_events[cmd_id] = event

        payload = {
            "id": cmd_id,
            "command": command,
            "params": params or {}
        }
        _bridge_state.command_queue.put(payload)

        # Wait for extension to process and reply via /response
        signaled = event.wait(timeout=timeout)

        with _bridge_state.lock:
            response = _bridge_state.pending_responses.pop(cmd_id, None)
            _bridge_state.response_events.pop(cmd_id, None)

        if not signaled or response is None:
            raise TimeoutError(f"Command '{command}' timed out after {timeout} seconds waiting for Chrome extension.")

        if response.get("status") == "error":
            raise RuntimeError(f"Chrome Extension error during '{command}': {response.get('error')}")

        return response.get("data", {})

    def capture_tab(
        self,
        output_path: str,
        tab_id: Optional[int] = None,
        url_match: Optional[str] = None,
        wait_ms: int = 400,
        timeout: float = 25.0,
        require_notebook: bool = True,
    ) -> str:
        """
        Request full-resolution visible tab screenshot from Chrome extension,
        decode the base64 PNG, and save to output_path.
        """
        logger.info(f"Requesting tab capture via Chrome Extension (target={url_match or tab_id or 'active'})...")
        data = self.send_command("CAPTURE_TAB", {
            "tabId": tab_id,
            "urlMatch": url_match,
            "activate": True,
            "waitMs": wait_ms,
            "format": "png",
            "requireNotebook": require_notebook,
        }, timeout=timeout)

        data_url = data.get("dataUrl", "")
        if not data_url or not data_url.startswith("data:image/"):
            raise ValueError(f"Invalid screenshot data received from Chrome extension: {data_url[:50]}...")

        # Parse base64 payload
        header, b64_str = data_url.split(",", 1)
        raw_bytes = base64.b64decode(b64_str)

        # Ensure directory exists and write image
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(raw_bytes)

        logger.info(f"Successfully captured and saved Chrome screenshot: {output_path} ({len(raw_bytes)} bytes)")
        return output_path

    def navigate_and_capture(
        self,
        url: str,
        output_path: str,
        wait_sec: int = 5,
        tab_id: Optional[int] = None,
        timeout: float = 40.0,
        open_new_tab: bool = False,
        require_notebook: bool = True,
    ) -> str:
        """
        Instruct extension to navigate to a target URL inside the logged-in Chrome browser,
        wait for dynamic render, and capture the resulting page.
        """
        target_tid = tab_id if tab_id is not None else self._automation_tab_id
        logger.info(f"Navigating logged-in Chrome tab to {url}...")
        nav_data = self.send_command("NAVIGATE_TAB", {
            "url": url,
            "tabId": target_tid,
            "waitSec": wait_sec,
            "openNewTab": open_new_tab if target_tid is None else False,
        }, timeout=timeout)

        nav_tid = nav_data.get("tabId") if isinstance(nav_data, dict) else None
        if nav_tid:
            self._automation_tab_id = nav_tid

        time.sleep(0.8)
        slug = url.rstrip("/").split("/")[-1]
        return self.capture_tab(
            output_path=output_path,
            tab_id=nav_tid or target_tid,
            url_match=slug if not (nav_tid or target_tid) else None,
            wait_ms=500,
            timeout=timeout,
            require_notebook=require_notebook,
        )

    def detect_kaggle_user(self, tab_id: Optional[int] = None, timeout: float = 12.0) -> Dict[str, Any]:
        """Detect the authenticated Kaggle user in the browser."""
        # Check if already cached from heartbeat
        cached = self.get_detected_user()
        if cached and cached.get("username"):
            return cached
        return self.send_command("DETECT_USER", {"tabId": tab_id}, timeout=timeout)

    def get_detected_user(self) -> Optional[Dict[str, Any]]:
        """Return the user object received from the latest extension heartbeat, if available."""
        with _bridge_state.lock:
            return dict(_bridge_state.detected_user) if _bridge_state.detected_user else None

    def fork_notebook(self, tab_id: Optional[int] = None, timeout: float = 15.0) -> Dict[str, Any]:
        """Trigger 'Copy & Edit' on the active Kaggle notebook."""
        return self.send_command("FORK_NOTEBOOK", {"tabId": tab_id}, timeout=timeout)

    def get_user_links(self) -> Dict[str, str]:
        """Return the dictionary of authentic public links synced by Chrome extension."""
        with _bridge_state.lock:
            return dict(_bridge_state.user_links)

    def grab_links_from_chrome(self, timeout: float = 20.0) -> Dict[str, str]:
        """Request Chrome Extension to inspect all open Kaggle tabs, resolve public notebook URLs, and return them."""
        logger.info("Requesting Chrome Extension to grab public Kaggle links from browser...")
        try:
            data = self.send_command("GRAB_LINKS", {}, timeout=timeout)
            if isinstance(data, dict):
                links = data.get("links", data)
                if isinstance(links, dict) and links:
                    with _bridge_state.lock:
                        _bridge_state.user_links.update(links)
                    return links
        except Exception as e:
            logger.debug(f"Direct GRAB_LINKS command note: {e}")
        # Fallback to whatever user_links were posted to /links
        with _bridge_state.lock:
            return dict(_bridge_state.user_links)

    def fork_and_rename_all(self, timeout: float = 90.0) -> Dict[str, Any]:
        """Instruct the Chrome Extension to navigate each reference notebook in the browser, execute 'Copy & Edit', rename titles, and capture screenshots."""
        logger.info("Instructing Chrome Extension to Copy & Edit all reference notebooks in browser...")
        return self.send_command("FORK_AND_RENAME_ALL", {}, timeout=timeout)


def main():
    parser = argparse.ArgumentParser(description="Auto-Assignment Kaggle Chrome Extension Bridge Server")
    parser.add_argument("--host", default="127.0.0.1", help="Binding host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Binding port (default: 8765)")
    args = parser.parse_args()

    bridge = ExtensionBridge(host=args.host, port=args.port)
    bridge.start()

    print("=" * 70)
    print(f" AUTO-ASSIGNMENT CHROME EXTENSION BRIDGE ACTIVE")
    print(f" Listening on: http://{args.host}:{args.port}")
    print(f" Load unpacked extension from: {os.path.abspath('extension')}")
    print("=" * 70)
    print("Press Ctrl+C to terminate.")

    try:
        while True:
            conn = bridge.is_connected()
            tabs = bridge.list_kaggle_tabs()
            state_str = "CONNECTED" if conn else "LISTENING (Extension not detected yet)"
            sys.stdout.write(f"\r[Bridge Status] {state_str} | Open Kaggle Tabs: {len(tabs)}    ")
            sys.stdout.flush()
            time.sleep(1.5)
    except KeyboardInterrupt:
        print("\nStopping Extension Bridge...")
        bridge.stop()


if __name__ == "__main__":
    main()
