#!/usr/bin/env python3
"""Unified Automation Pipeline for Smart Manufacturing Coding Challenge (Tasks A-D).

Generates and executes strictly the instructed Jupyter Notebook deliverable:
`Smart_Manufacturing_Assignment/Smart_Manufacturing_Solution.ipynb`.
"""

import os
import json
import platform
import argparse
import logging

from notebook_generator import SmartMfgNotebookBuilder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("SmartMfgAutomation")


def detect_default_author() -> str:
    try:
        sys_name = platform.system()
        udd = None
        if sys_name == "Windows":
            la = os.environ.get("LOCALAPPDATA")
            if la:
                udd = os.path.join(la, "Google", "Chrome", "User Data")
        elif sys_name == "Darwin":
            udd = os.path.expanduser("~/Library/Application Support/Google/Chrome")
        elif sys_name == "Linux":
            udd = os.path.expanduser("~/.config/google-chrome")
        if udd:
            ls_path = os.path.join(udd, "Local State")
            if os.path.exists(ls_path):
                data = json.load(open(ls_path, "r", encoding="utf-8"))
                cache = data.get("profile", {}).get("info_cache", {})
                last = data.get("profile", {}).get("last_used", "Default")
                info = cache.get(last) or cache.get("Default") or {}
                return info.get("gaia_name") or info.get("name") or "Data Science Intern"
    except Exception:
        pass
    return "Data Science Intern"


def prompt_author(default_author: str, args: argparse.Namespace) -> str:
    if args.author:
        return args.author.strip()
    if args.non_interactive:
        return default_author
    try:
        entered = input(f"Enter Student / Author full name [default: {default_author}]: ").strip()
        if entered:
            return entered
    except EOFError:
        pass
    return default_author


def parse_args() -> argparse.Namespace:
    default_out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Smart_Manufacturing_Assignment"))
    parser = argparse.ArgumentParser(description="Smart Manufacturing Coding Challenge Automation (Tasks A-D)")
    parser.add_argument("--output-root", default=default_out, help="Target output directory")
    parser.add_argument("--author", default=None, help="Explicit student/author name")
    parser.add_argument("-y", "--non-interactive", action="store_true", help="Skip interactive prompt")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    author_name = prompt_author(detect_default_author(), args)
    out_root = os.path.abspath(args.output_root)
    nb_path = os.path.join(out_root, "Smart_Manufacturing_Solution.ipynb")

    logger.info(f"Building & executing Smart Manufacturing Notebook | Student: {author_name}")
    SmartMfgNotebookBuilder(nb_path).build_and_save(author_name=author_name)
    logger.info(f"DELIVERABLE READY: {nb_path}")


if __name__ == "__main__":
    main()
