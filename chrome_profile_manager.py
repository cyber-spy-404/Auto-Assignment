"""Chrome Profile Manager and Dynamic Account Auto-Detection Engine.

Discovers, enumerates, and attaches to Google Chrome browser profiles across
Windows, macOS, and Linux. Automatically detects whichever Kaggle account is
currently logged in to the browser and dynamically locates their assignment notebooks.
"""

import os
import re
import sys
import json
import logging
import platform
import sqlite3
import shutil
import tempfile
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger("ChromeProfileManager")


class ChromeProfileManager:
    """Manages discovery and selection of Chrome profiles and auto-detects logged-in accounts."""

    @staticmethod
    def get_chrome_user_data_dir() -> Optional[str]:
        """Detects the default Chrome User Data directory for the current OS."""
        system = platform.system()
        if system == "Windows":
            local_appdata = os.environ.get("LOCALAPPDATA")
            if local_appdata:
                cand = os.path.join(local_appdata, "Google", "Chrome", "User Data")
                if os.path.exists(cand):
                    return cand
        elif system == "Darwin":
            cand = os.path.expanduser("~/Library/Application Support/Google/Chrome")
            if os.path.exists(cand):
                return cand
        elif system == "Linux":
            cand = os.path.expanduser("~/.config/google-chrome")
            if os.path.exists(cand):
                return cand
        return None

    @classmethod
    def list_profiles(cls, user_data_dir: Optional[str] = None) -> List[Dict[str, Any]]:
        """Parses Chrome's 'Local State' to discover all user profiles on this machine."""
        udd = user_data_dir or cls.get_chrome_user_data_dir()
        if not udd or not os.path.exists(udd):
            logger.warning(f"Chrome User Data directory not found: {udd}")
            return []

        local_state_path = os.path.join(udd, "Local State")
        if not os.path.exists(local_state_path):
            logger.warning(f"Local State file not found in {udd}")
            return []

        profiles = []
        try:
            with open(local_state_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            info_cache = data.get("profile", {}).get("info_cache", {})
            last_used = data.get("profile", {}).get("last_used", "Default")

            for folder, info in info_cache.items():
                profile_entry = {
                    "folder": folder,
                    "name": info.get("name", folder),
                    "email": info.get("user_name", ""),
                    "gaia_name": info.get("gaia_name", ""),
                    "is_last_used": folder == last_used,
                    "profile_dir": os.path.join(udd, folder),
                }
                profiles.append(profile_entry)

            # Sort so last used or Default appears first
            profiles.sort(key=lambda x: (not x["is_last_used"], x["folder"] != "Default", x["folder"]))
        except Exception as e:
            logger.error(f"Error parsing Chrome Local State: {e}")

        return profiles

    @classmethod
    def resolve_profile(cls, identifier: Optional[str] = None, user_data_dir: Optional[str] = None) -> Tuple[str, str, Dict[str, Any]]:
        """Resolves a profile identifier (folder, display name, or email) to an exact folder name.

        Returns: (user_data_dir, profile_folder, profile_info)
        """
        udd = user_data_dir or cls.get_chrome_user_data_dir()
        profiles = cls.list_profiles(udd)

        if not profiles:
            logger.info("No Chrome profiles detected; falling back to default configuration.")
            return (udd or "", "Default", {"folder": "Default", "name": "Default", "email": ""})

        if identifier:
            id_clean = identifier.strip()
            id_lower = id_clean.lower()
            # Pass 1: Exact case match (disambiguates e.g. 'ASWIF' vs 'Aswif')
            for p in profiles:
                if (
                    p["folder"] == id_clean
                    or p["name"] == id_clean
                    or p["email"] == id_clean
                ):
                    logger.info(f"Matched Chrome Profile (exact): [{p['folder']}] '{p['name']}' ({p['email']})")
                    return (udd, p["folder"], p)
            # Pass 2: Case-insensitive match by folder, name, or email
            for p in profiles:
                if (
                    p["folder"].lower() == id_lower
                    or p["name"].lower() == id_lower
                    or p["email"].lower() == id_lower
                ):
                    logger.info(f"Matched Chrome Profile: [{p['folder']}] '{p['name']}' ({p['email']})")
                    return (udd, p["folder"], p)
            logger.warning(f"Profile identifier '{identifier}' not found. Available profiles:")
            for p in profiles:
                logger.warning(f"  - [{p['folder']}] Name: '{p['name']}' | Email: '{p['email']}'")

        if not identifier:
            kaggle_profile = cls.find_kaggle_profile(udd)
            if kaggle_profile:
                logger.info(
                    f"Auto-detected Chrome profile with active Kaggle session: "
                    f"[{kaggle_profile['folder']}] '{kaggle_profile['name']}' ({kaggle_profile['email']})"
                )
                return (udd, kaggle_profile["folder"], kaggle_profile)

        # Default to first profile (last used)
        chosen = profiles[0]
        logger.info(f"Selected Active Chrome Profile: [{chosen['folder']}] '{chosen['name']}' ({chosen['email']})")
        return (udd, chosen["folder"], chosen)

    @classmethod
    def find_kaggle_profile(cls, user_data_dir: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Scans all Chrome profiles to identify which profile has already opened or visited Kaggle."""
        udd = user_data_dir or cls.get_chrome_user_data_dir()
        if not udd or not os.path.exists(udd):
            return None

        profiles = cls.list_profiles(udd)
        best_profile = None
        latest_time = 0

        for p in profiles:
            hist_path = os.path.join(udd, p["folder"], "History")
            if os.path.exists(hist_path):
                temp_db = os.path.join(os.environ.get("TEMP", "."), f"detect_k_{p['folder']}.db")
                try:
                    shutil.copy2(hist_path, temp_db)
                    conn = sqlite3.connect(temp_db)
                    cur = conn.cursor()
                    cur.execute(
                        "SELECT url, last_visit_time FROM urls WHERE url LIKE '%kaggle.com%' ORDER BY last_visit_time DESC LIMIT 1"
                    )
                    row = cur.fetchone()
                    conn.close()
                    if os.path.exists(temp_db):
                        os.remove(temp_db)
                    if row and row[1] > latest_time:
                        latest_time = row[1]
                        best_profile = p
                        p["recent_kaggle_url"] = row[0]
                except Exception:
                    pass

        return best_profile

    @classmethod
    def detect_kaggle_user_from_history(
        cls, user_data_dir: Optional[str] = None, profile_folder: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Inspects Chrome History SQLite database for the selected profile to accurately detect the Kaggle username and author display name."""
        udd = user_data_dir or cls.get_chrome_user_data_dir()
        if not udd or not profile_folder:
            return None

        hist_path = os.path.join(udd, profile_folder, "History")
        if not os.path.exists(hist_path):
            return None

        temp_db = os.path.join(tempfile.gettempdir(), f"detect_hist_{profile_folder}_{os.getpid()}.db")
        try:
            shutil.copy2(hist_path, temp_db)
            conn = sqlite3.connect(temp_db)
            cur = conn.cursor()
            cur.execute("""
                SELECT url, title, last_visit_time FROM urls 
                WHERE url LIKE '%kaggle.com/%' 
                ORDER BY last_visit_time DESC LIMIT 150
            """)
            rows = cur.fetchall()
            conn.close()
            if os.path.exists(temp_db):
                try:
                    os.remove(temp_db)
                except Exception:
                    pass

            system_slugs = {
                'code', 'kernels', 'competitions', 'datasets', 'learn', 'discussions',
                'models', 'benchmarks', 'community', 'rankings', 'account', 'signin',
                'login', 'register', 'terms', 'privacy', 'docs', 'search', 'work', 'me'
            }

            detected_candidate = None
            best_display = None

            for url, title, _ in rows:
                clean_title = (title or "").strip()
                # 1. Match profile home: kaggle.com/<username>
                m_prof = re.search(r"kaggle\.com/([a-zA-Z0-9_-]+)(?:\?.*)?$", url)
                if m_prof:
                    u = m_prof.group(1).lower()
                    if u not in system_slugs:
                        disp = None
                        if clean_title and clean_title != "Kaggle":
                            disp = clean_title.replace("| Kaggle", "").replace("- Kaggle", "").strip()
                        return {"username": u, "display_name": disp, "source": "history_profile_page", "url": url}

                # 2. Match notebook URL: kaggle.com/code/<username>/...
                m_code = re.search(r"kaggle\.com/code/([a-zA-Z0-9_-]+)/", url)
                if m_code:
                    u = m_code.group(1).lower()
                    if u not in system_slugs and u not in ['saptarsi', 'new']:
                        disp = None
                        if clean_title and "|" in clean_title:
                            parts = [p.strip() for p in clean_title.split("|")]
                            for p in parts:
                                if p and not any(k in p.lower() for k in ['kaggle', 'notebook', 'assignment', 'editor', 'code', 'linear', 'regression', 'dataset']):
                                    disp = p
                                    break
                        if not detected_candidate:
                            detected_candidate = {"username": u, "display_name": disp, "source": "history_code_url", "url": url}
                        if disp and not detected_candidate.get("display_name"):
                            detected_candidate["display_name"] = disp

            if detected_candidate:
                logger.info(f"Detected Kaggle user '@{detected_candidate['username']}' from profile history for '{profile_folder}'")
                return detected_candidate
        except Exception as e:
            logger.debug(f"History introspection note: {e}")

        return None

    @classmethod
    def detect_logged_in_kaggle_user(cls, driver, user_data_dir: Optional[str] = None, profile_folder: Optional[str] = None) -> Dict[str, Any]:
        """Inspects the browser session or history database to auto-detect whichever Kaggle account is currently logged in."""
        logger.info("Detecting logged-in Kaggle account in Chrome...")
        user_info = {"is_logged_in": False, "username": None, "display_name": None}

        try:
            driver.set_page_load_timeout(20)
            driver.get("https://www.kaggle.com/me")
            current_url = driver.current_url

            # If logged in, https://www.kaggle.com/me redirects to https://www.kaggle.com/<username>
            if "kaggle.com" in current_url and "account/login" not in current_url and "register" not in current_url:
                parts = current_url.split("kaggle.com/")
                if len(parts) > 1:
                    raw_user = parts[1].split("/")[0].split("?")[0].strip()
                    if raw_user and raw_user not in ["me", "account", "code", "datasets"]:
                        user_info["is_logged_in"] = True
                        user_info["username"] = raw_user
                        user_info["display_name"] = driver.title.split("|")[0].strip() or raw_user
                        logger.info(f"Auto-detected logged-in Kaggle user from browser redirect: '{raw_user}'")
                        return user_info

            # Check JS Kaggle State object if available
            try:
                js_username = driver.execute_script(
                    "return (window.Kaggle && window.Kaggle.State && window.Kaggle.State.user && window.Kaggle.State.user.userName) || null;"
                )
                if js_username:
                    user_info["is_logged_in"] = True
                    user_info["username"] = js_username
                    logger.info(f"Auto-detected logged-in Kaggle user from page state: '{js_username}'")
                    return user_info
            except Exception:
                pass

        except Exception as e:
            logger.warning(f"Could not auto-detect Kaggle logged-in user via browser redirect: {e}")

        # Fallback to Chrome profile history if live session was in guest clone mode
        if user_data_dir and profile_folder:
            hist_info = cls.detect_kaggle_user_from_history(user_data_dir, profile_folder)
            if hist_info and hist_info.get("username"):
                user_info["is_logged_in"] = True
                user_info["username"] = hist_info["username"]
                user_info["display_name"] = hist_info.get("display_name")
                logger.info(f"Auto-detected Kaggle account from profile history: @{hist_info['username']}")
                return user_info

        logger.info("No active Kaggle login detected in browser session (guest mode).")
        return user_info

    REFERENCE_KAGGLE_NOTEBOOKS = {
        "a1_main": "https://www.kaggle.com/code/saptarsi/citations-analysis",
        "a1_ref": "https://www.kaggle.com/code/saptarsi/linear-regression-sg",
        "a2_main": "https://www.kaggle.com/code/saptarsi/decision-tree-sg",
        "a2_3_ref": "https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest",
        "a3_main": "https://www.kaggle.com/code/saptarsi/voting-classifiers",
    }

    @classmethod
    def get_reference_notebook_links(cls) -> Dict[str, str]:
        """Returns the canonical reference Kaggle notebook URLs instructed in the assignment PDF."""
        return dict(cls.REFERENCE_KAGGLE_NOTEBOOKS)

    @classmethod
    def get_user_notebook_links(cls, username: Optional[str] = None) -> Dict[str, str]:
        """Generates dynamic Kaggle assignment links for ANY given or auto-detected username."""
        user = username.strip() if username else "guest_researcher"
        return {
            "a1_main": f"https://www.kaggle.com/code/{user}/assignment-1-citations-analysis-regression",
            "a1_ref": f"https://www.kaggle.com/code/{user}/assignment-1-ref-linear-regression-advertising",
            "a2_main": f"https://www.kaggle.com/code/{user}/assignment-2-decision-tree-random-forest",
            "a2_3_ref": f"https://www.kaggle.com/code/{user}/assign-2-3-ref-bagging-boosting-random-forest",
            "a3_main": f"https://www.kaggle.com/code/{user}/assignment-3-boosting-voting-classifiers",
        }
