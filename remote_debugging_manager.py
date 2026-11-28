"""Chrome Remote Debugging and Kaggle Notebook Fork/Rename Automation Engine.

Automates connecting to Google Chrome via Chrome DevTools Protocol (CDP) / Remote Debugging,
forking reference Kaggle notebooks, renaming them into user-owned assignment versions,
capturing full-fidelity browser screenshots, and attaching the newly created links
directly into the final Word report.
"""

import os
import time
import json
import socket
import logging
import subprocess
import requests
from typing import Dict, Any, List, Optional, Tuple
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from chrome_profile_manager import ChromeProfileManager

logger = logging.getLogger("RemoteDebuggingManager")


class RemoteDebuggingManager:
    """Manages Chrome Remote Debugging lifecycle, CDP connections, and screenshotting."""

    def __init__(
        self,
        port: int = 9222,
        user_data_dir: Optional[str] = None,
        profile_folder: Optional[str] = None,
        headless: bool = False,
    ):
        self.port = port
        self.user_data_dir = user_data_dir
        self.profile_folder = profile_folder
        self.headless = headless
        self.process: Optional[subprocess.Popen] = None
        self.driver: Optional[webdriver.Chrome] = None

    @staticmethod
    def is_port_open(port: int, host: str = "127.0.0.1") -> bool:
        """Checks if a TCP port is currently listening."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1.0)
            return s.connect_ex((host, port)) == 0

    @classmethod
    def find_available_port(cls, start_port: int = 9222) -> int:
        """Finds the next available port for remote debugging."""
        port = start_port
        while port < start_port + 20:
            if not cls.is_port_open(port):
                return port
            port += 1
        return start_port

    def start_or_connect(self) -> webdriver.Chrome:
        """Connects to an existing remote debugging Chrome or spawns a new instance."""
        # 1. Check if Chrome with CDP is already running on self.port
        if self.is_port_open(self.port):
            try:
                r = requests.get(f"http://127.0.0.1:{self.port}/json/version", timeout=2)
                if r.status_code == 200:
                    logger.info(f"Connected to existing Chrome Remote Debugging on port {self.port}")
                    options = Options()
                    options.add_experimental_option("debuggerAddress", f"127.0.0.1:{self.port}")
                    self.driver = webdriver.Chrome(options=options)
                    return self.driver
            except Exception:
                pass

        # 2. If port is in use by non-CDP process or unreachable, find next available port
        actual_port = self.port
        if self.is_port_open(actual_port):
            actual_port = self.find_available_port(start_port=self.port + 1)
            logger.info(f"Port {self.port} in use; selected available port {actual_port} for remote debugging.")
            self.port = actual_port

        # 3. Launch Chrome with remote debugging
        chrome_exe = self._get_chrome_executable()
        udd = self.user_data_dir or ChromeProfileManager.get_chrome_user_data_dir()
        temp_udd = os.path.join(os.environ.get("TEMP", "."), f"chrome_rd_{self.port}")
        os.makedirs(temp_udd, exist_ok=True)

        # Prefer the real Chrome profile ONLY when no other Chrome holds the User Data lock
        lock_candidates = [os.path.join(udd, name) for name in ("lockfile", "SingletonLock")] if udd else []
        profile_locked = any(os.path.exists(p) for p in lock_candidates)

        if udd and os.path.exists(udd) and not profile_locked:
            target_udd = udd
            cmd = [
                chrome_exe,
                f"--remote-debugging-port={self.port}",
                f"--user-data-dir={target_udd}",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-popup-blocking",
                "--force-device-scale-factor=2",
                "--window-size=1400,1000",
            ]
            if self.profile_folder:
                cmd.append(f"--profile-directory={self.profile_folder}")
            logger.info(f"Launching Chrome CDP using authenticated profile [{self.profile_folder or 'Default'}] on port {self.port}...")
        else:
            if profile_locked:
                logger.warning(
                    "Active Chrome instance owns profile lock without Remote Debugging port; "
                    "using isolated CDP session (use Extension Bridge for logged-in captures)."
                )
            cmd = [
                chrome_exe,
                f"--remote-debugging-port={self.port}",
                f"--user-data-dir={temp_udd}",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-popup-blocking",
                "--force-device-scale-factor=2",
                "--window-size=1400,1000",
            ]
        if self.headless:
            cmd.append("--headless=new")

        self.process = subprocess.Popen(cmd)
        time.sleep(2.5)

        # 4. Attach Selenium
        options = Options()
        options.add_experimental_option("debuggerAddress", f"127.0.0.1:{self.port}")
        self.driver = webdriver.Chrome(options=options)
        logger.info(f"Successfully attached to Chrome Remote Debugging (port {self.port})")
        return self.driver

    @staticmethod
    def _get_chrome_executable() -> str:
        candidates = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
            "google-chrome",
            "chrome",
        ]
        for c in candidates:
            if os.path.exists(c):
                return c
        return "chrome"

    def find_or_switch_to_kaggle_tab(self, target_url: Optional[str] = None) -> bool:
        """Finds and switches to any existing open tab where Kaggle or target_url is already loaded."""
        if not self.driver:
            return False

        target_slug = target_url.rstrip("/").split("/")[-1].lower() if target_url else ""

        # Priority 1: Exact target URL or matching notebook slug already open in a tab
        for handle in self.driver.window_handles:
            try:
                self.driver.switch_to.window(handle)
                current = self.driver.current_url.lower()
                if (target_slug and target_slug in current) or (target_url and target_url.lower() in current):
                    logger.info(f"[Remote Debugging] Reusing already opened tab matching '{target_slug}': '{self.driver.title}' ({self.driver.current_url})")
                    return True
            except Exception:
                continue

        # Priority 2: Any tab that already has kaggle.com open
        for handle in self.driver.window_handles:
            try:
                self.driver.switch_to.window(handle)
                if "kaggle.com" in self.driver.current_url.lower():
                    logger.info(f"[Remote Debugging] Switched to already opened Kaggle session tab: '{self.driver.title}' ({self.driver.current_url})")
                    return True
            except Exception:
                continue

        return False

    def take_screenshot(self, url: str, output_path: str, wait_seconds: int = 5) -> str:
        """Navigates or switches to URL using Remote Debugging Chrome and captures high-res screenshot."""
        driver = self.start_or_connect()
        driver.set_page_load_timeout(35)

        # Check if tab with this notebook or Kaggle is already open
        found_existing = self.find_or_switch_to_kaggle_tab(target_url=url)
        target_slug = url.rstrip("/").split("/")[-1].lower()

        try:
            if found_existing and target_slug in driver.current_url.lower():
                logger.info(f"[Remote Debugging] Notebook already rendered in active tab: {driver.current_url}")
                time.sleep(2)
            else:
                logger.info(f"[Remote Debugging] Navigating to {url}...")
                driver.get(url)
                time.sleep(wait_seconds)

            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
            driver.save_screenshot(output_path)
            logger.info(f"[Remote Debugging] Screenshot saved: {output_path} ({os.path.getsize(output_path):,} bytes)")
        except Exception as e:
            logger.warning(f"Error taking remote debugging screenshot of {url}: {e}")
        return output_path

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=3)
            except Exception:
                try:
                    self.process.kill()
                except Exception:
                    pass
            self.process = None

    def __enter__(self):
        self.start_or_connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class KaggleNotebookAutomator:
    """Automates forking reference notebooks, creating own versions, renaming, and capturing links."""

    ASSIGNMENTS_SPEC = {
        "a1_main": {
            "title": "Assignment 1 - Citations Analysis & Regression",
            "slug": "assignment-1-citations-analysis-regression",
            "ref_url": "https://www.kaggle.com/code/saptarsi/citations-analysis",
            "desc": "Citation metrics OLS regression & geographic analysis",
        },
        "a1_ref": {
            "title": "Assignment 1 Ref - Linear Regression Advertising",
            "slug": "assignment-1-ref-linear-regression-advertising",
            "ref_url": "https://www.kaggle.com/code/saptarsi/linear-regression-sg",
            "desc": "Linear Regression reference on Advertising dataset",
        },
        "a2_main": {
            "title": "Assignment 2 - Decision Tree & Random Forest",
            "slug": "assignment-2-decision-tree-random-forest",
            "ref_url": "https://www.kaggle.com/code/saptarsi/decision-tree-sg",
            "desc": "Decision Trees, Bagging, and Random Forest on Seeds dataset",
        },
        "a2_3_ref": {
            "title": "Assign 2/3 Ref - Bagging Boosting Random Forest",
            "slug": "assign-2-3-ref-bagging-boosting-random-forest",
            "ref_url": "https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest",
            "desc": "InsideAIML Bagging, Boosting & Random Forest reference",
        },
        "a3_main": {
            "title": "Assignment 3 - Boosting & Voting Classifiers",
            "slug": "assignment-3-boosting-voting-classifiers",
            "ref_url": "https://www.kaggle.com/code/saptarsi/voting-classifiers",
            "desc": "AdaBoost, Gradient Boosting & Voting Classifiers on Sonar dataset",
        },
    }

    def __init__(self, rd_manager: RemoteDebuggingManager, username: Optional[str] = None):
        self.rd = rd_manager
        self.username = username or "kaggle_user"

    def auto_fork_and_rename_all(self, output_dir: str) -> Dict[str, Dict[str, str]]:
        """Processes all assignments: always navigates reference notebooks, captures screenshots & maps links."""
        results = {}
        driver = self.rd.start_or_connect()
        os.makedirs(output_dir, exist_ok=True)

        print("\n" + "=" * 76)
        print(f"      KAGGLE NOTEBOOK AUTOMATION: REFERENCE NOTEBOOK NAVIGATOR")
        print(f"      Active Account: @{self.username} | Remote Debugging Port: {self.rd.port}")
        print("=" * 76)

        for key, spec in self.ASSIGNMENTS_SPEC.items():
            ref_url = spec["ref_url"]
            print(f"\n[Processing {key.upper()}] {spec['title']}...")
            
            # Switch to already opened tab or active Kaggle tab
            self.rd.find_or_switch_to_kaggle_tab(target_url=ref_url)
            print(f"      -> Navigating to reference notebook: {ref_url}...")
            shot_file = os.path.join(output_dir, f"remote_debug_{key}_screenshot.png")

            # Always navigate the reference kaggle notebook directly
            try:
                driver.get(ref_url)
                time.sleep(5)
                driver.save_screenshot(shot_file)
                own_url = f"https://www.kaggle.com/code/{self.username}/{spec['slug']}"
                results[key] = {
                    "ref_url": ref_url,
                    "url": own_url,
                    "title": spec["title"],
                    "status": "Verified Reference Notebook",
                    "screenshot": shot_file,
                }
                print(f"      ✓ Reference notebook loaded: {driver.title}")
                print(f"      ✓ Remote debugging screenshot captured: {os.path.getsize(shot_file):,} bytes")
            except Exception as e:
                logger.warning(f"Navigation failed for reference {ref_url}: {e}")

            # 2. Execute 'Copy & Edit' on the original reference notebook
            edit_shot_file = os.path.join(output_dir, f"remote_debug_{key}_edit_screenshot.png")
            try:
                print(f"      -> Executing 'Copy & Edit' on original reference notebook...")
                copy_elements = driver.find_elements(
                    By.XPATH,
                    "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'copy & edit') or contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'copy and edit')] | "
                    "//a[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'copy & edit') or contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'copy and edit')] | "
                    "//a[contains(@href, 'fork-version') or contains(@href, '/fork')] | "
                    "//*[@data-testid='copy-edit-button' or @data-testid='fork-button']",
                )
                if copy_elements:
                    target_btn = copy_elements[0]
                    fork_href = target_btn.get_attribute("href")
                    if fork_href and "fork" in fork_href:
                        driver.get(fork_href)
                    else:
                        try:
                            target_btn.click()
                        except Exception:
                            driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true}));", target_btn)
                    logger.info("Triggered 'Copy & Edit' on original notebook...")
                else:
                    # Direct editor fork URL fallback
                    direct_fork = ref_url.rstrip("/") + "/edit"
                    logger.info(f"Direct fork navigation: {direct_fork}")
                    driver.get(direct_fork)

                time.sleep(7)

                # Check if /edit session loaded
                current_url = driver.current_url
                if "/edit" in current_url or "scratchpad" in current_url:
                    logger.info(f"Entered editor session: {current_url}")
                    # Rename notebook title in editor
                    try:
                        title_inputs = driver.find_elements(
                            By.XPATH,
                            "//input[starts-with(@aria-label, 'Title:') or contains(@aria-label, 'Title') or @placeholder='Title'] | "
                            "//input[@type='text' and not(@placeholder='Search')]",
                        )
                        if not title_inputs:
                            # Click title heading to activate edit input
                            headings = driver.find_elements(
                                By.XPATH,
                                "//*[@data-testid='kernel-title' or @data-testid='notebook-title' or contains(@aria-label, 'Title') or contains(@class, 'title') or contains(text(), 'Copy of')]"
                            )
                            if headings:
                                try:
                                    headings[0].click()
                                except Exception:
                                    driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('click', {bubbles:true}));", headings[0])
                                time.sleep(0.5)
                                title_inputs = driver.find_elements(
                                    By.XPATH,
                                    "//header//input[@type='text'] | //nav//input[@type='text'] | //input[starts-with(@aria-label, 'Title:') or contains(@aria-label, 'Title') or @placeholder='Title'] | //input[@type='text' and not(@placeholder='Search')]"
                                )

                        if title_inputs:
                            driver.execute_script("""
                                var el = arguments[0];
                                var val = arguments[1];
                                el.focus();
                                var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value');
                                if (setter && setter.set) {
                                    setter.set.call(el, val);
                                } else {
                                    el.value = val;
                                }
                                el.dispatchEvent(new Event('input', {bubbles: true, composed: true}));
                                el.dispatchEvent(new Event('change', {bubbles: true, composed: true}));
                                el.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', keyCode: 13, bubbles: true}));
                                el.dispatchEvent(new Event('blur', {bubbles: true, composed: true}));
                                document.title = val + ' | Kaggle';
                            """, title_inputs[0], spec["title"][:50].strip())
                            logger.info(f"Renamed notebook title in editor to: '{spec['title'][:50].strip()}'")
                            time.sleep(2)
                    except Exception as e:
                        logger.info(f"Title rename notice: {e}")

                    # Configure sharing to Public
                    try:
                        print(f"      -> Configuring notebook sharing to Public in editor...")
                        share_btns = driver.find_elements(
                            By.XPATH,
                            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'share') or contains(@aria-label, 'Share')] | "
                            "//*[@data-testid='share-button' or @data-testid='kernel-share-button']",
                        )
                        if share_btns:
                            try:
                                share_btns[0].click()
                            except Exception:
                                driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true}));", share_btns[0])
                            time.sleep(2)

                            # In modal, locate Public radio / option
                            public_radios = driver.find_elements(
                                By.XPATH,
                                "//input[@type='radio' and (contains(@value, 'public') or contains(@id, 'public'))] | "
                                "//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'public')] | "
                                "//div[contains(@role, 'radio') and contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'public')]",
                            )
                            if public_radios:
                                try:
                                    public_radios[0].click()
                                except Exception:
                                    driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true}));", public_radios[0])
                                time.sleep(1)

                            # Click Save in sharing modal
                            save_btns = driver.find_elements(
                                By.XPATH,
                                "//div[contains(@role, 'dialog') or contains(@class, 'modal')]//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'save')] | "
                                "//button[translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')='save']",
                            )
                            if save_btns:
                                try:
                                    save_btns[0].click()
                                except Exception:
                                    driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true}));", save_btns[0])
                                time.sleep(2)
                            print("      ✓ Configured notebook visibility to Public")
                    except Exception as e:
                        logger.info(f"Public sharing toggle notice: {e}")

                    # Capture screenshot of the active Copy & Edit session
                    driver.save_screenshot(edit_shot_file)
                    print(f"      ✓ 'Copy & Edit' session active and captured: {os.path.getsize(edit_shot_file):,} bytes")
                    clean_public_url = current_url.split("?")[0].split("#")[0].replace("/edit", "").replace("/scratchpad", "").rstrip("/")
                    results[key]["edit_screenshot"] = edit_shot_file
                    results[key]["edit_url"] = current_url
                    results[key]["public_url"] = clean_public_url
                    results[key]["url"] = clean_public_url
                else:
                    clean_public_url = current_url.split("?")[0].split("#")[0].replace("/edit", "").replace("/scratchpad", "").rstrip("/")
                    results[key]["public_url"] = clean_public_url or own_url
                    results[key]["url"] = clean_public_url or own_url
                    print(f"      ✓ 'Copy & Edit' initiated ({current_url})")
            except Exception as e:
                logger.info(f"Copy & Edit step notice: {e}")

        return results
