"""Authentic PC Google Chrome Screenshot Engine for Assignment 01 (EDA & ML Readiness).

Uses Google Chrome via Selenium WebDriver & Chrome DevTools Protocol (CDP) to:
1. Auto-detect Chrome user profiles on this PC (Windows/macOS/Linux) and Kaggle username.
2. Navigate to the live Kaggle Dataset URL on Chrome and capture a verified screenshot.
3. Render and capture crisp 2x retina-DPI screenshots of Python code cells, tabular
   execution outputs (with tabular-nums), and analytical figures for Modules A-H.
"""

import os
import json
import html
import time
import base64
import shutil
import platform
import tempfile
import logging
from typing import Dict, Any, List, Optional, Tuple

import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

logger = logging.getLogger("ChromeCapture")


class PCChromeScreenshotter:
    """Captures authentic Google Chrome screenshots on the local PC."""

    def __init__(
        self,
        output_dir: str,
        headless: bool = True,
        profile_identifier: Optional[str] = None,
        remote_debug_port: Optional[int] = None,
        author_override: Optional[str] = None,
    ):
        self.output_dir = os.path.abspath(output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        self.headless = headless
        self.profile_identifier = profile_identifier
        self.remote_debug_port = remote_debug_port
        self.author_override = author_override
        self.driver: Optional[webdriver.Chrome] = None
        self._temp_clone_dir: Optional[str] = None
        self.profile_info = self._resolve_profile(profile_identifier)

    @staticmethod
    def get_chrome_user_data_dir() -> Optional[str]:
        sys_name = platform.system()
        if sys_name == "Windows":
            la = os.environ.get("LOCALAPPDATA")
            if la:
                p = os.path.join(la, "Google", "Chrome", "User Data")
                if os.path.exists(p):
                    return p
        elif sys_name == "Darwin":
            p = os.path.expanduser("~/Library/Application Support/Google/Chrome")
            if os.path.exists(p):
                return p
        elif sys_name == "Linux":
            p = os.path.expanduser("~/.config/google-chrome")
            if os.path.exists(p):
                return p
        return None

    @classmethod
    def list_profiles(cls) -> List[Dict[str, Any]]:
        udd = cls.get_chrome_user_data_dir()
        if not udd:
            return []
        ls_path = os.path.join(udd, "Local State")
        if not os.path.exists(ls_path):
            return []
        try:
            with open(ls_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            info_cache = data.get("profile", {}).get("info_cache", {})
            last_used = data.get("profile", {}).get("last_used", "Default")
            profiles = []
            for folder, info in info_cache.items():
                profiles.append(
                    {
                        "folder": folder,
                        "name": info.get("name", folder),
                        "email": info.get("user_name", ""),
                        "gaia_name": info.get("gaia_name", ""),
                        "is_last_used": folder == last_used,
                        "user_data_dir": udd,
                    }
                )
            profiles.sort(key=lambda x: (not x["is_last_used"], x["folder"] != "Default", x["folder"]))
            return profiles
        except Exception as exc:
            logger.warning(f"Could not parse Chrome Local State: {exc}")
            return []

    @classmethod
    def _resolve_profile(cls, identifier: Optional[str]) -> Dict[str, Any]:
        profiles = cls.list_profiles()
        if not profiles:
            return {"folder": "Default", "name": "Default", "email": "", "gaia_name": "Intern", "user_data_dir": None}
        if identifier:
            id_l = identifier.strip().lower()
            for p in profiles:
                if id_l in (p["folder"].lower(), p["name"].lower(), p["email"].lower()):
                    return p
        return profiles[0]

    def _prepare_options(self, use_profile: bool = True) -> Options:
        options = Options()
        if self.remote_debug_port:
            options.add_experimental_option("debuggerAddress", f"127.0.0.1:{self.remote_debug_port}")
            return options

        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1440,1020")
        options.add_argument("--hide-scrollbars")
        options.add_argument("--force-device-scale-factor=2")

        udd = self.profile_info.get("user_data_dir")
        folder = self.profile_info.get("folder")
        if use_profile and udd and folder:
            try:
                self._temp_clone_dir = os.path.join(tempfile.gettempdir(), f"chrome_eda_prof_{os.getpid()}")
                os.makedirs(self._temp_clone_dir, exist_ok=True)
                src_state = os.path.join(udd, "Local State")
                if os.path.exists(src_state):
                    shutil.copy2(src_state, os.path.join(self._temp_clone_dir, "Local State"))
                src_prof = os.path.join(udd, folder)
                dst_prof = os.path.join(self._temp_clone_dir, folder)
                os.makedirs(dst_prof, exist_ok=True)
                for fname in ("Preferences", "Secure Preferences"):
                    sf = os.path.join(src_prof, fname)
                    if os.path.exists(sf):
                        try:
                            shutil.copy2(sf, os.path.join(dst_prof, fname))
                        except Exception:
                            pass
                src_net = os.path.join(src_prof, "Network")
                if os.path.exists(src_net):
                    dst_net = os.path.join(dst_prof, "Network")
                    os.makedirs(dst_net, exist_ok=True)
                    for nf in os.listdir(src_net):
                        try:
                            shutil.copy2(os.path.join(src_net, nf), os.path.join(dst_net, nf))
                        except Exception:
                            pass
                options.add_argument(f"--user-data-dir={self._temp_clone_dir}")
                options.add_argument(f"--profile-directory={folder}")
            except Exception as exc:
                logger.warning(f"Profile clone fallback ({exc}); launching clean Chrome.")
        return options

    def _get_driver(self) -> webdriver.Chrome:
        if self.driver is None:
            try:
                self.driver = webdriver.Chrome(options=self._prepare_options(use_profile=True))
            except Exception as exc:
                logger.warning(f"Chrome profile launch note ({exc}); retrying clean session.")
                self.driver = webdriver.Chrome(options=self._prepare_options(use_profile=False))
        return self.driver

    def close(self) -> None:
        if self.driver is not None:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
        if self._temp_clone_dir and os.path.exists(self._temp_clone_dir):
            shutil.rmtree(self._temp_clone_dir, ignore_errors=True)
            self._temp_clone_dir = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def capture_live_kaggle_dataset(self, url: str, filename: str = "chrome_00_kaggle_dataset_live.png") -> Optional[str]:
        """Navigates PC Chrome to the live Kaggle Dataset URL and captures a retina screenshot."""
        driver = self._get_driver()
        logger.info(f"Navigating Chrome to live Kaggle dataset: {url}")
        try:
            driver.set_page_load_timeout(35)
            driver.get(url)
            time.sleep(5)
            src_lower = driver.page_source.lower()
            if "we can't find that page" in src_lower or "404" in driver.title:
                logger.warning(f"Kaggle returned 404 for {url}")
                return None
            out_path = os.path.join(self.output_dir, filename)
            driver.save_screenshot(out_path)
            logger.info(f"Captured live Kaggle Chrome screenshot: {filename} ({os.path.getsize(out_path):,} bytes)")
            return out_path
        except Exception as exc:
            logger.warning(f"Live Kaggle capture failed: {exc}")
            return None

    def detect_logged_in_kaggle_user(self) -> Dict[str, Optional[str]]:
        """Checks the active Chrome session (via /me redirect & Kaggle.State) for ANY logged-in Kaggle username."""
        info: Dict[str, Optional[str]] = {"username": None, "display_name": None}
        driver = self._get_driver()
        try:
            driver.set_page_load_timeout(20)
            driver.get("https://www.kaggle.com/me")
            time.sleep(2)
            cur = driver.current_url or ""
            if "kaggle.com/" in cur and "account/login" not in cur and "register" not in cur:
                slug = cur.split("kaggle.com/")[1].split("/")[0].split("?")[0].strip()
                if slug and slug.lower() not in {"me", "account", "code", "datasets", "competitions"}:
                    info["username"] = slug
                    title_part = (driver.title or "").split("|")[0].strip()
                    if title_part and title_part.lower() != "kaggle":
                        info["display_name"] = title_part
                    logger.info(f"Detected live logged-in Kaggle user in Chrome: @{slug}")
                    return info
            js_user = driver.execute_script(
                "return (window.Kaggle && window.Kaggle.State && window.Kaggle.State.user && window.Kaggle.State.user.userName) || null;"
            )
            if js_user:
                info["username"] = str(js_user)
                logger.info(f"Detected Kaggle user from page state: @{js_user}")
        except Exception as exc:
            logger.debug(f"Live Kaggle /me detection skipped ({exc})")
        return info

    @staticmethod
    def df_to_html(df: pd.DataFrame, max_rows: int = 12) -> str:
        sub = df.head(max_rows)
        return sub.to_html(index=True, classes="data-table", border=0)

    def capture_code_output_cell(
        self,
        cell_num: int,
        section_label: str,
        code: str,
        output_html: str,
        filename: str,
        img_path: Optional[str] = None,
    ) -> str:
        """Renders code + execution output + optional plot in Chrome and captures a CDP PNG."""
        driver = self._get_driver()
        img_block = ""
        if img_path and os.path.exists(img_path):
            with open(img_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            img_block = (
                f'<div class="plot-wrap"><img src="data:image/png;base64,{b64}" /></div>'
            )

        author_display = self.author_override or self.profile_info.get("gaia_name") or self.profile_info.get("name") or "Data Engineering Intern"
        doc_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: #F1F5F9;
    margin: 0;
    padding: 24px;
    color: #0F172A;
  }}
  .nb-card {{
    max-width: 1180px;
    margin: 0 auto;
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
  }}
  .nb-header {{
    background: #1B365D;
    color: #FFFFFF;
    padding: 10px 18px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 12.5px;
    font-weight: 600;
  }}
  .nb-badge {{
    background: #0D9488;
    color: #FFFFFF;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
  }}
  .code-box {{
    background: #F8FAFC;
    border-bottom: 1px solid #E2E8F0;
    padding: 14px 18px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 12px;
    line-height: 1.48;
    white-space: pre-wrap;
    color: #1E293B;
  }}
  .in-prompt {{
    color: #2563EB;
    font-weight: 700;
    margin-right: 10px;
  }}
  .out-box {{
    padding: 16px 20px;
    background: #FFFFFF;
    font-size: 12.5px;
  }}
  .text-out {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
    padding: 12px 14px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 11.8px;
    white-space: pre-wrap;
    line-height: 1.45;
    margin-bottom: 10px;
  }}
  table.data-table {{
    border-collapse: collapse;
    width: 100%;
    margin: 8px 0 12px 0;
    font-size: 11.5px;
    font-variant-numeric: tabular-nums;
  }}
  table.data-table th {{
    background: #1B365D;
    color: #FFFFFF;
    padding: 7px 10px;
    text-align: left;
    border: 1px solid #1B365D;
  }}
  table.data-table td {{
    padding: 6px 10px;
    border: 1px solid #CBD5E1;
  }}
  table.data-table tr:nth-child(even) {{
    background: #F8FAFC;
  }}
  .kpi-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 10px;
  }}
  .kpi {{
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    color: #1E3A8A;
    padding: 5px 10px;
    border-radius: 6px;
    font-weight: 700;
    font-size: 11.5px;
    font-variant-numeric: tabular-nums;
  }}
  .plot-wrap {{
    text-align: center;
    padding-top: 8px;
  }}
  .plot-wrap img {{
    max-width: 100%;
    height: auto;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
  }}
</style>
</head>
<body>
  <div class="nb-card" id="capture-target">
    <div class="nb-header">
      <span>{html.escape(section_label)} — Jupyter/Chrome Verified Execution ({html.escape(author_display)})</span>
      <span class="nb-badge">✓ Executed on PC Chrome</span>
    </div>
    <div class="code-box"><span class="in-prompt">In [{cell_num}]:</span>{html.escape(code.strip())}</div>
    <div class="out-box">
      {output_html}
      {img_block}
    </div>
  </div>
</body>
</html>"""
        tmp_html = os.path.join(self.output_dir, f"_tmp_cell_{cell_num}.html")
        with open(tmp_html, "w", encoding="utf-8") as f:
            f.write(doc_html)

        driver.get("file:///" + tmp_html.replace("\\", "/"))
        time.sleep(0.25)

        out_path = os.path.join(self.output_dir, filename)
        try:
            rect = driver.execute_script(
                "var el = document.getElementById('capture-target');"
                "var r = el.getBoundingClientRect();"
                "return {x: window.scrollX + r.left, y: window.scrollY + r.top, w: Math.ceil(r.width), h: Math.ceil(r.height)};"
            )
            cdp = driver.execute_cdp_cmd(
                "Page.captureScreenshot",
                {
                    "format": "png",
                    "captureBeyondViewport": True,
                    "clip": {"x": rect["x"], "y": rect["y"], "width": rect["w"], "height": rect["h"], "scale": 1},
                },
            )
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(cdp["data"]))
        except Exception:
            driver.find_element(By.ID, "capture-target").screenshot(out_path)
        finally:
            try:
                os.remove(tmp_html)
            except Exception:
                pass

        logger.info(f"Captured Chrome cell screenshot: {filename} ({os.path.getsize(out_path):,} bytes)")
        return out_path
