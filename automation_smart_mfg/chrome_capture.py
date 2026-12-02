"""Authentic PC Google Chrome Screenshot Engine for Smart Manufacturing Assignment."""

import os
import json
import html
import time
import base64
import shutil
import platform
import tempfile
import logging
from typing import Dict, Any, List, Optional

import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

logger = logging.getLogger("SmartMfgChromeCapture")


class PCChromeScreenshotter:
    """Captures 2x-DPI Google Chrome screenshots of live UCI dataset pages and executed code cells."""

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
            data = json.load(open(ls_path, "r", encoding="utf-8"))
            info_cache = data.get("profile", {}).get("info_cache", {})
            last_used = data.get("profile", {}).get("last_used", "Default")
            profiles = [
                {
                    "folder": folder,
                    "name": info.get("name", folder),
                    "email": info.get("user_name", ""),
                    "gaia_name": info.get("gaia_name", ""),
                    "is_last_used": folder == last_used,
                    "user_data_dir": udd,
                }
                for folder, info in info_cache.items()
            ]
            profiles.sort(key=lambda x: (not x["is_last_used"], x["folder"] != "Default", x["folder"]))
            return profiles
        except Exception as exc:
            logger.warning(f"Could not parse Chrome Local State: {exc}")
            return []

    @classmethod
    def _resolve_profile(cls, identifier: Optional[str]) -> Dict[str, Any]:
        profiles = cls.list_profiles()
        if not profiles:
            return {"folder": "Default", "name": "Default", "email": "", "gaia_name": "Data Science Intern", "user_data_dir": None}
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
        options.add_argument("--window-size=1440,1000")
        options.add_argument("--hide-scrollbars")
        options.add_argument("--force-device-scale-factor=2")

        udd = self.profile_info.get("user_data_dir")
        folder = self.profile_info.get("folder")
        if use_profile and udd and folder:
            try:
                self._temp_clone_dir = os.path.join(tempfile.gettempdir(), f"chrome_sm_{os.getpid()}")
                os.makedirs(self._temp_clone_dir, exist_ok=True)
                src_state = os.path.join(udd, "Local State")
                if os.path.exists(src_state):
                    shutil.copy2(src_state, os.path.join(self._temp_clone_dir, "Local State"))
                dst_prof = os.path.join(self._temp_clone_dir, folder)
                os.makedirs(dst_prof, exist_ok=True)
                for fname in ("Preferences", "Secure Preferences"):
                    sf = os.path.join(udd, folder, fname)
                    if os.path.exists(sf):
                        try:
                            shutil.copy2(sf, os.path.join(dst_prof, fname))
                        except Exception:
                            pass
                options.add_argument(f"--user-data-dir={self._temp_clone_dir}")
                options.add_argument(f"--profile-directory={folder}")
            except Exception:
                pass
        return options

    def _get_driver(self) -> webdriver.Chrome:
        if self.driver is None:
            try:
                self.driver = webdriver.Chrome(options=self._prepare_options(use_profile=True))
            except Exception:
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

    def capture_live_page(self, url: str, filename: str = "chrome_00_uci_dataset_live.png") -> Optional[str]:
        driver = self._get_driver()
        logger.info(f"Navigating Chrome to live UCI dataset page: {url}")
        try:
            driver.set_page_load_timeout(35)
            driver.get(url)
            time.sleep(4)
            out_path = os.path.join(self.output_dir, filename)
            driver.save_screenshot(out_path)
            logger.info(f"Captured live UCI screenshot: {filename} ({os.path.getsize(out_path):,} bytes)")
            return out_path
        except Exception as exc:
            logger.warning(f"Live UCI capture failed: {exc}")
            return None

    def capture_code_output_cell(
        self,
        cell_num: int,
        section_label: str,
        code: str,
        output_html: str,
        filename: str,
        img_path: Optional[str] = None,
    ) -> str:
        driver = self._get_driver()
        img_block = ""
        if img_path and os.path.exists(img_path):
            b64 = base64.b64encode(open(img_path, "rb").read()).decode("utf-8")
            img_block = f'<div class="plot-wrap"><img src="data:image/png;base64,{b64}" /></div>'
        author_display = self.author_override or self.profile_info.get("gaia_name") or self.profile_info.get("name") or "Data Science Intern"
        doc_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:#F1F5F9;padding:24px;margin:0;color:#0F172A;}}
        .card{{max-width:1160px;margin:0 auto;background:#fff;border:1px solid #CBD5E1;border-radius:8px;overflow:hidden;box-shadow:0 4px 10px rgba(15,23,42,.05);}}
        .code{{background:#F8FAFC;border-bottom:1px solid #E2E8F0;padding:14px 18px;font-family:"Cascadia Code",Consolas,monospace;font-size:12px;white-space:pre-wrap;line-height:1.45;}}
        .in{{color:#2563EB;font-weight:700;margin-right:10px;}}
        .out{{padding:16px 20px;font-size:12.5px;}}
        .kpis{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px;}}
        .kpi{{background:#EFF6FF;border:1px solid #BFDBFE;color:#1E3A8A;padding:5px 10px;border-radius:6px;font-weight:700;font-size:11.5px;font-variant-numeric:tabular-nums;}}
        table{{border-collapse:collapse;width:100%;margin-top:6px;font-size:11.5px;font-variant-numeric:tabular-nums;}}
        th{{background:#1B365D;color:#fff;padding:7px 10px;text-align:left;border:1px solid #1B365D;}}
        td{{padding:6px 10px;border:1px solid #CBD5E1;}}
        tr:nth-child(even){{background:#F8FAFC;}}
        .plot-wrap{{text-align:center;padding-top:10px;}}
        .plot-wrap img{{max-width:100%;border-radius:6px;border:1px solid #E2E8F0;}}
        </style></head><body><div class="card" id="cap">
        <div class="code"><span class="in">In [{cell_num}]:</span>{html.escape(code.strip())}</div>
        <div class="out">{output_html}{img_block}</div></div></body></html>"""
        tmp = os.path.join(self.output_dir, f"_tmp_sm_{cell_num}.html")
        open(tmp, "w", encoding="utf-8").write(doc_html)
        driver.get("file:///" + tmp.replace("\\", "/"))
        time.sleep(0.25)
        out_p = os.path.join(self.output_dir, filename)
        try:
            rect = driver.execute_script("var r=document.getElementById('cap').getBoundingClientRect();return {x:window.scrollX+r.left,y:window.scrollY+r.top,w:Math.ceil(r.width),h:Math.ceil(r.height)};")
            cdp = driver.execute_cdp_cmd("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True, "clip": {"x": rect["x"], "y": rect["y"], "width": rect["w"], "height": rect["h"], "scale": 1}})
            open(out_p, "wb").write(base64.b64decode(cdp["data"]))
        except Exception:
            driver.find_element(By.ID, "cap").screenshot(out_p)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        logger.info(f"Captured Chrome screenshot: {filename} ({os.path.getsize(out_p):,} bytes)")
        return out_p
