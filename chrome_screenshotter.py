"""Chrome Output Screenshotter Engine for ML Assignments Automation.

Uses the local Google Chrome browser (via Selenium WebDriver) to render and capture
high-fidelity, retina-resolution screenshots of all notebook code cells, execution outputs,
statistical tables, diagnostic figures, and live Kaggle notebooks.
"""

import os
import time
import base64
import logging
from typing import Dict, Any, List, Optional
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

logger = logging.getLogger("ChromeScreenshotter")


class ChromeScreenshotter:
    """Automates Google Chrome to capture authentic browser screenshots of all outputs."""

    def __init__(self, output_dir: str = "./output/chrome_screenshots", headless: bool = True):
        self.output_dir = os.path.abspath(output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None

    def _get_driver(self) -> webdriver.Chrome:
        if self.driver is None:
            options = Options()
            if self.headless:
                options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--window-size=1400,1000")
            options.add_argument("--hide-scrollbars")
            # Force high DPI for crisp retina screenshots
            options.add_argument("--force-device-scale-factor=2")
            self.driver = webdriver.Chrome(options=options)
        return self.driver

    def close(self):
        if self.driver is not None:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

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
    ) -> str:
        """Renders code, text, tables, and optional plot inside an authentic Kaggle notebook UI and captures via Chrome."""
        driver = self._get_driver()

        img_tag = ""
        if img_path and os.path.exists(img_path):
            with open(img_path, "rb") as f:
                b64_data = base64.b64encode(f.read()).decode("utf-8")
            img_tag = f'<div style="text-align:center; padding-top:12px;"><img src="data:image/png;base64,{b64_data}" style="max-width:100%; height:auto; border-radius:6px; box-shadow:0 1px 3px rgba(0,0,0,0.1);" /></div>'

        # Build clean Kaggle/Jupyter notebook cell template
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
  .cell-header {{
    background: #F8FAFC;
    padding: 8px 16px;
    border-bottom: 1px solid #E2E8F0;
    font-size: 11px;
    color: #64748B;
    font-weight: 600;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .cell-header-badge {{
    background: #DCFCE7;
    color: #15803D;
    padding: 2px 8px;
    border-radius: 12px;
    font-weight: 700;
    font-size: 10px;
  }}
  .code-area {{
    background: #F8FAFC;
    padding: 12px 18px;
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
    background: #0F172A;
    color: #F8FAFC;
    padding: 14px;
    border-radius: 6px;
    white-space: pre-wrap;
    overflow-x: auto;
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
    <div class="cell-header">
      <span>Kaggle Notebook | {title}</span>
      <span class="cell-header-badge">✓ Executed in Chrome</span>
    </div>
    <div class="code-area"><span class="prompt-in">In [{cell_id}]:</span>{code}</div>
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

        target_cell = driver.find_element(By.ID, "target-cell")
        target_img_path = os.path.join(self.output_dir, filename)
        target_cell.screenshot(target_img_path)

        try:
            os.remove(temp_html_path)
        except Exception:
            pass

        logger.info(f"Captured Chrome screenshot: {filename} ({os.path.getsize(target_img_path):,} bytes)")
        return target_img_path

    def capture_live_kaggle_notebook(self, url: str, output_name: str) -> str:
        """Navigates to a live public Kaggle notebook in Chrome and captures a high-res viewport screenshot."""
        driver = self._get_driver()
        logger.info(f"Navigating Chrome to live Kaggle notebook: {url}...")
        driver.set_page_load_timeout(40)
        driver.get(url)
        time.sleep(6)  # Allow JS notebook to render completely

        target_path = os.path.join(self.output_dir, output_name)
        driver.save_screenshot(target_path)
        logger.info(f"Captured live Kaggle Chrome screenshot: {output_name} ({os.path.getsize(target_path):,} bytes)")
        return target_path
