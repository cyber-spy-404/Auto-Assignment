#!/usr/bin/env python3
"""
test_extension_bridge.py
========================
Automated test suite verifying the bidirectional communication between
the Python ExtensionBridge and the Chrome extension endpoints.
"""

import os
import sys
import time
import json
import base64
import urllib.request
import threading
import unittest
from PIL import Image
import io

from extension_bridge import ExtensionBridge, _bridge_state

TEST_PORT = 8799
TEST_HOST = "127.0.0.1"


class TestExtensionBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bridge = ExtensionBridge(host=TEST_HOST, port=TEST_PORT)
        cls.bridge.start()
        time.sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        cls.bridge.stop()

    def test_01_health_endpoint(self):
        url = f"http://{TEST_HOST}:{TEST_PORT}/health"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(data.get("status"), "ok")

    def test_02_heartbeat_and_tabs(self):
        # Simulate extension posting heartbeat
        url = f"http://{TEST_HOST}:{TEST_PORT}/heartbeat"
        mock_payload = {
            "extensionVersion": "1.0.0",
            "tabs": [
                {
                    "id": 101,
                    "url": "https://www.kaggle.com/saptarsi/citations-analysis",
                    "title": "Citations Analysis | Kaggle",
                    "active": True
                },
                {
                    "id": 102,
                    "url": "https://www.kaggle.com/saptarsi/linear-regression-sg",
                    "title": "Linear Regression SG | Kaggle",
                    "active": False
                }
            ]
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(mock_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            self.assertEqual(resp.status, 200)

        # Check Python bridge sees it as connected
        self.assertTrue(self.bridge.is_connected())
        tabs = self.bridge.list_kaggle_tabs()
        self.assertEqual(len(tabs), 2)
        self.assertEqual(tabs[0]["id"], 101)
        self.assertIn("citations-analysis", tabs[0]["url"])

    def test_03_capture_tab_flow(self):
        # Generate a real small test PNG in memory to encode as base64 dataUrl
        img = Image.new("RGB", (640, 480), color=(2, 132, 199))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64_png = base64.b64encode(buf.getvalue()).decode("utf-8")
        data_url = f"data:image/png;base64,{b64_png}"

        # Background simulator for Chrome extension polling and responding
        def extension_simulator():
            # Wait for command in poll
            poll_url = f"http://{TEST_HOST}:{TEST_PORT}/poll"
            resp_url = f"http://{TEST_HOST}:{TEST_PORT}/response"

            for _ in range(10):
                time.sleep(0.2)
                try:
                    with urllib.request.urlopen(poll_url, timeout=2) as r:
                        task = json.loads(r.read().decode("utf-8"))
                        if task.get("command") == "CAPTURE_TAB":
                            cmd_id = task.get("id")
                            # Post back success response
                            res_payload = {
                                "id": cmd_id,
                                "command": "CAPTURE_TAB",
                                "status": "success",
                                "data": {
                                    "dataUrl": data_url,
                                    "tabId": 101,
                                    "url": "https://www.kaggle.com/saptarsi/citations-analysis"
                                }
                            }
                            req = urllib.request.Request(
                                resp_url,
                                data=json.dumps(res_payload).encode("utf-8"),
                                headers={"Content-Type": "application/json"},
                                method="POST"
                            )
                            with urllib.request.urlopen(req, timeout=2) as post_r:
                                pass
                            break
                except Exception:
                    pass

        sim_thread = threading.Thread(target=extension_simulator, daemon=True)
        sim_thread.start()

        out_file = os.path.abspath("output/test_bridge_capture.png")
        if os.path.exists(out_file):
            os.remove(out_file)

        saved_path = self.bridge.capture_tab(output_path=out_file, timeout=5.0)
        self.assertEqual(saved_path, out_file)
        self.assertTrue(os.path.exists(out_file))
        self.assertGreater(os.path.getsize(out_file), 100)

        # Verify it's a valid readable image with correct dimensions
        with Image.open(out_file) as verified_img:
            self.assertEqual(verified_img.size, (640, 480))

        if os.path.exists(out_file):
            os.remove(out_file)

    def test_04_fork_and_rename_all_flow(self):
        # Simulator for FORK_AND_RENAME_ALL
        def fork_simulator():
            poll_url = f"http://{TEST_HOST}:{TEST_PORT}/poll"
            resp_url = f"http://{TEST_HOST}:{TEST_PORT}/response"
            for _ in range(15):
                time.sleep(0.15)
                try:
                    with urllib.request.urlopen(poll_url, timeout=2) as r:
                        task = json.loads(r.read().decode("utf-8"))
                        if task.get("command") == "FORK_AND_RENAME_ALL":
                            cmd_id = task.get("id")
                            mock_results = {
                                "a1_main": {
                                    "key": "a1_main",
                                    "refUrl": "https://www.kaggle.com/code/saptarsi/citations-analysis",
                                    "title": "Assignment 1 - Multi-Channel Advertising",
                                    "editUrl": "https://www.kaggle.com/code/jagannathbarman/assignment-1-multi-channel/edit",
                                    "inEditor": True,
                                    "screenshot": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
                                },
                                "a2_main": {
                                    "key": "a2_main",
                                    "refUrl": "https://www.kaggle.com/code/saptarsi/decision-tree-sg",
                                    "title": "Assignment 2 - Decision Tree Classifier",
                                    "editUrl": "https://www.kaggle.com/code/jagannathbarman/assignment-2-decision-tree/edit",
                                    "inEditor": True,
                                    "screenshot": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
                                }
                            }
                            res_payload = {
                                "id": cmd_id,
                                "command": "FORK_AND_RENAME_ALL",
                                "status": "success",
                                "data": mock_results
                            }
                            req = urllib.request.Request(
                                resp_url,
                                data=json.dumps(res_payload).encode("utf-8"),
                                headers={"Content-Type": "application/json"},
                                method="POST"
                            )
                            with urllib.request.urlopen(req, timeout=2):
                                pass
                            break
                except Exception:
                    pass

        t = threading.Thread(target=fork_simulator, daemon=True)
        t.start()

        results = self.bridge.fork_and_rename_all(timeout=6.0)
        self.assertIn("a1_main", results)
        self.assertIn("a2_main", results)
        self.assertTrue(results["a1_main"]["inEditor"])
        self.assertIn("/edit", results["a1_main"]["editUrl"])

    def test_05_navigate_and_capture_tracks_tab_id(self):
        img = Image.new("RGB", (320, 240), color=(15, 118, 110))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        data_url = f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"
        seen_commands = []

        def nav_simulator():
            poll_url = f"http://{TEST_HOST}:{TEST_PORT}/poll"
            resp_url = f"http://{TEST_HOST}:{TEST_PORT}/response"
            for _ in range(25):
                time.sleep(0.1)
                try:
                    with urllib.request.urlopen(poll_url, timeout=2) as r:
                        task = json.loads(r.read().decode("utf-8"))
                        cmd = task.get("command")
                        if cmd in ("NAVIGATE_TAB", "CAPTURE_TAB"):
                            seen_commands.append((cmd, task.get("params", {})))
                            if cmd == "NAVIGATE_TAB":
                                data = {"tabId": 777, "url": task["params"]["url"], "title": "Citations Analysis | Kaggle"}
                            else:
                                data = {"tabId": 777, "dataUrl": data_url, "url": "https://www.kaggle.com/code/saptarsi/citations-analysis"}
                            req = urllib.request.Request(
                                resp_url,
                                data=json.dumps({"id": task["id"], "command": cmd, "status": "success", "data": data}).encode("utf-8"),
                                headers={"Content-Type": "application/json"},
                                method="POST",
                            )
                            with urllib.request.urlopen(req, timeout=2):
                                pass
                            if len(seen_commands) >= 2:
                                break
                except Exception:
                    pass

        t = threading.Thread(target=nav_simulator, daemon=True)
        t.start()
        out_file = os.path.abspath("output/test_nav_capture.png")
        if os.path.exists(out_file):
            os.remove(out_file)
        saved = self.bridge.navigate_and_capture(
            url="https://www.kaggle.com/code/saptarsi/citations-analysis",
            output_path=out_file,
            wait_sec=1,
            open_new_tab=True,
            timeout=6.0,
        )
        self.assertEqual(saved, out_file)
        self.assertEqual(seen_commands[0][0], "NAVIGATE_TAB")
        self.assertEqual(seen_commands[1][0], "CAPTURE_TAB")
        self.assertEqual(seen_commands[1][1].get("tabId"), 777)
        self.assertTrue(seen_commands[1][1].get("requireNotebook"))
        self.assertEqual(self.bridge._automation_tab_id, 777)
        if os.path.exists(out_file):
            os.remove(out_file)


if __name__ == "__main__":
    unittest.main()
