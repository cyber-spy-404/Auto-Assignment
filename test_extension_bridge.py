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


if __name__ == "__main__":
    unittest.main()
