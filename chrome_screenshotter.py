"""Chrome Output Screenshotter Engine for ML Assignments Automation.

Uses Google Chrome (via Selenium WebDriver) to render and capture high-fidelity,
retina-resolution screenshots of all notebook code cells, execution outputs,
statistical tables, diagnostic figures, and live Kaggle notebooks.
Supports specifying multi-profile Chrome installations and auto-detecting logged-in accounts.
"""

import os
import html
import time
import base64
import shutil
import tempfile
import logging
from typing import Dict, Any, List, Optional
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

logger = logging.getLogger("ChromeScreenshotter")


class ChromeScreenshotter:
    """Automates Google Chrome to capture authentic browser screenshots of all outputs."""

    def __init__(
        self,
        output_dir: str = "./output/chrome_screenshots",
        headless: bool = True,
        user_data_dir: Optional[str] = None,
        profile_folder: Optional[str] = None,
    ):
        self.output_dir = os.path.abspath(output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        self.headless = headless
        self.user_data_dir = user_data_dir
        self.profile_folder = profile_folder
        self.driver: Optional[webdriver.Chrome] = None
        self._temp_clone_dir: Optional[str] = None

    def _prepare_options(self, use_profile: bool = True) -> Options:
        options = Options()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1400,1000")
        options.add_argument("--hide-scrollbars")
        options.add_argument("--force-device-scale-factor=2")

        if use_profile and self.user_data_dir and self.profile_folder:
            # Create a safe non-locking clone of profile to prevent DevToolsActivePort lock conflicts
            try:
                self._temp_clone_dir = os.path.join(
                    tempfile.gettempdir(), f"chrome_auto_profile_{os.getpid()}"
                )
                os.makedirs(self._temp_clone_dir, exist_ok=True)
                src_state = os.path.join(self.user_data_dir, "Local State")
                if os.path.exists(src_state):
                    shutil.copy2(src_state, os.path.join(self._temp_clone_dir, "Local State"))

                src_prof = os.path.join(self.user_data_dir, self.profile_folder)
                dst_prof = os.path.join(self._temp_clone_dir, self.profile_folder)
                os.makedirs(dst_prof, exist_ok=True)

                for item in ["Preferences", "Secure Preferences"]:
                    src_f = os.path.join(src_prof, item)
                    if os.path.exists(src_f):
                        try:
                            shutil.copy2(src_f, os.path.join(dst_prof, item))
                        except Exception:
                            pass

                src_net = os.path.join(src_prof, "Network")
                if os.path.exists(src_net):
                    dst_net = os.path.join(dst_prof, "Network")
                    os.makedirs(dst_net, exist_ok=True)
                    for f in os.listdir(src_net):
                        try:
                            shutil.copy2(os.path.join(src_net, f), os.path.join(dst_net, f))
                        except Exception:
                            pass

                options.add_argument(f"--user-data-dir={self._temp_clone_dir}")
                options.add_argument(f"--profile-directory={self.profile_folder}")
                logger.info(f"Loaded Chrome Profile: '{self.profile_folder}' into isolated session")
            except Exception as e:
                logger.warning(f"Could not clone Chrome profile ({e}); falling back to clean session.")

        return options

    def _get_driver(self) -> webdriver.Chrome:
        if self.driver is None:
            try:
                options = self._prepare_options(use_profile=True)
                self.driver = webdriver.Chrome(options=options)
            except Exception as e:
                logger.warning(f"Profile initialization encountered error ({e}); launching clean Chrome.")
                options = self._prepare_options(use_profile=False)
                self.driver = webdriver.Chrome(options=options)
        return self.driver

    def close(self):
        if self.driver is not None:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

        if self._temp_clone_dir and os.path.exists(self._temp_clone_dir):
            try:
                shutil.rmtree(self._temp_clone_dir, ignore_errors=True)
            except Exception:
                pass
            self._temp_clone_dir = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def screenshot_notebook_cell(
        self,
        cell_id: int,
        title: str,
        code: str,
        output_html: str,
        filename: str,
        img_path: Optional[str] = None,
        author: str = "Active User",
    ) -> str:
        """Renders code, text, tables, and optional plot inside an authentic Kaggle notebook UI and captures via Chrome."""
        driver = self._get_driver()

        img_tag = ""
        if img_path and os.path.exists(img_path):
            with open(img_path, "rb") as f:
                b64_data = base64.b64encode(f.read()).decode("utf-8")
            img_tag = f'<div style="text-align:center; padding-top:12px;"><img src="data:image/png;base64,{b64_data}" style="max-width:100%; height:auto; border-radius:6px; box-shadow:0 1px 3px rgba(0,0,0,0.1);" /></div>'

        html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: #F1F5F9;
    padding: 30px;
    margin: 0;
  }}
  .notebook-container {{
    max-width: 1100px;
    margin: 0 auto;
  }}
  .cell {{
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05), 0 2px 4px -2px rgba(0,0,0,0.05);
    overflow: hidden;
  }}
  .code-area {{
    background: #F8FAFC;
    padding: 14px 18px;
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
    font-size: 12.5px;
    color: #1E293B;
    line-height: 1.5;
    border-bottom: 1px solid #E2E8F0;
    white-space: pre-wrap;
  }}
  .prompt-in {{
    color: #2563EB;
    font-weight: 700;
    margin-right: 12px;
    user-select: none;
  }}
  .prompt-out {{
    color: #DC2626;
    font-weight: 700;
    margin-right: 12px;
    user-select: none;
  }}
  .output-area {{
    padding: 18px 24px;
    font-size: 13px;
    color: #0F172A;
    background: #FFFFFF;
  }}
  table {{
    border-collapse: collapse;
    width: 100%;
    margin-top: 8px;
    font-size: 12px;
    font-variant-numeric: tabular-nums;
  }}
  th, td {{
    border: 1px solid #CBD5E1;
    padding: 8px 14px;
    text-align: left;
  }}
  th {{
    background: #1B365D;
    color: #FFFFFF;
    font-weight: 600;
  }}
  tr:nth-child(even) {{
    background: #F8FAFC;
  }}
  .text-output {{
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 12px;
    background: #F8FAFC;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    padding: 14px 16px;
    border-radius: 6px;
    white-space: pre-wrap;
    overflow-x: auto;
    line-height: 1.45;
  }}
  .metric-badge {{
    display: inline-block;
    padding: 4px 10px;
    border-radius: 4px;
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    color: #1E40AF;
    font-weight: 700;
    margin-right: 8px;
    margin-bottom: 8px;
    font-variant-numeric: tabular-nums;
  }}
</style>
</head>
<body>
<div class="notebook-container">
  <div class="cell" id="target-cell">
    <div class="code-area"><span class="prompt-in">In [{cell_id}]:</span>{html.escape(str(code))}</div>
    <div class="output-area">
      {output_html}
      {img_tag}
    </div>
  </div>
</div>
</body>
</html>"""

        temp_html_path = os.path.join(self.output_dir, f"temp_cell_{cell_id}.html")
        with open(temp_html_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        file_url = "file:///" + temp_html_path.replace("\\", "/")
        driver.get(file_url)
        time.sleep(0.3)

        target_img_path = os.path.join(self.output_dir, filename)
        captured_via_cdp = False
        try:
            rect = driver.execute_script(
                "var el = document.getElementById('target-cell');"
                "var r = el.getBoundingClientRect();"
                "return {x: window.scrollX + r.left, y: window.scrollY + r.top, w: Math.ceil(r.width), h: Math.ceil(r.height)};"
            )
            cdp_res = driver.execute_cdp_cmd("Page.captureScreenshot", {
                "format": "png",
                "captureBeyondViewport": True,
                "clip": {
                    "x": rect["x"],
                    "y": rect["y"],
                    "width": rect["w"],
                    "height": rect["h"],
                    "scale": 1,
                },
            })
            if cdp_res and cdp_res.get("data"):
                with open(target_img_path, "wb") as img_f:
                    img_f.write(base64.b64decode(cdp_res["data"]))
                captured_via_cdp = True
        except Exception as cdp_err:
            logger.debug(f"CDP beyond-viewport capture fallback notice ({filename}): {cdp_err}")

        if not captured_via_cdp:
            target_cell = driver.find_element(By.ID, "target-cell")
            target_cell.screenshot(target_img_path)

        try:
            os.remove(temp_html_path)
        except Exception:
            pass

        logger.info(f"Captured Chrome screenshot: {filename} ({os.path.getsize(target_img_path):,} bytes)")
        return target_img_path

    def capture_live_kaggle_notebook(self, url: str, output_name: str) -> Optional[str]:
        """Navigates to a live Kaggle notebook in Chrome and captures a high-res viewport screenshot."""
        driver = self._get_driver()
        logger.info(f"Navigating Chrome to live Kaggle notebook: {url}...")
        try:
            driver.set_page_load_timeout(35)
            driver.get(url)
            time.sleep(6)  # Allow JS kernel and output cells to hydrate

            # 404 Validation: Ensure page is NOT Kaggle's "We can't find that page" error
            page_src = driver.page_source.lower()
            if "we can't find that page" in page_src or "page not found" in driver.title.lower() or "404" in driver.title:
                logger.warning(f"Kaggle returned 404 error page for {url}. Discarding screenshot.")
                return None

            target_path = os.path.join(self.output_dir, output_name)
            driver.save_screenshot(target_path)
            if os.path.exists(target_path) and os.path.getsize(target_path) > 65000:
                logger.info(f"Captured live Kaggle Chrome screenshot: {output_name} ({os.path.getsize(target_path):,} bytes)")
                return target_path
            elif os.path.exists(target_path):
                os.remove(target_path)
                return None
        except Exception as e:
            logger.warning(f"Could not screenshot live Kaggle notebook {url}: {e}")
        return None
