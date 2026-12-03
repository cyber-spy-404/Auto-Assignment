#!/usr/bin/env python3
"""Unified Automation Pipeline for Assignment 01 (Data Engineering, EDA & ML Readiness).

Strictly generates the deliverable structure instructed by
`Internship_Assignment_01_Data_Engineering_EDA.pdf` (Sections 6 & 7):
- Dataset/Original_Dataset.csv (unchanged) & Dataset/Cleaned_Dataset.csv
- Notebook/Complete_EDA_and_Data_Engineering.ipynb (executed top-to-bottom)
- Visualizations/ (13 analytical plots including workflow diagram)
- Report/Final_Technical_Report.pdf
- README.md
"""

import os
import sys
import json
import platform
import argparse
import logging
from typing import Dict, Any, Optional, Tuple

from data_acquisition import KaggleDatasetManager
from eda_engine import HotelBookingEDAPipeline
from notebook_generator import ExecutedNotebookBuilder
from pdf_report_generator import TechnicalPDFReportBuilder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("EDAAutomation")


def detect_default_profile_identity() -> Tuple[str, Optional[str]]:
    """Reads Chrome Local State (if present) using pure stdlib to prefill default Author and email handle."""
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
                author = info.get("gaia_name") or info.get("name") or "Data Engineering Intern"
                email = info.get("user_name", "")
                handle = email.split("@")[0].strip().lower() if "@" in email else None
                return author, handle
    except Exception:
        pass
    return "Data Engineering Intern", None


def normalize_kaggle_username(raw: Optional[str]) -> Optional[str]:
    """Cleans '@handle' or full 'https://www.kaggle.com/handle' inputs into a bare Kaggle username."""
    if not raw:
        return None
    s = raw.strip().lstrip("@")
    for prefix in ("https://www.kaggle.com/", "http://www.kaggle.com/", "https://kaggle.com/", "http://kaggle.com/"):
        if s.lower().startswith(prefix):
            s = s[len(prefix):]
    if s.lower().startswith("code/"):
        s = s[5:]
    s = s.split("/")[0].split("?")[0].split("#")[0].strip()
    return s or None


def prompt_user_identity(
    default_author: str,
    default_kaggle: Optional[str],
    args: argparse.Namespace,
) -> Tuple[str, Optional[str]]:
    """Prompts for Author Name and Kaggle username when not passed via CLI."""
    author = args.author or default_author
    kaggle_user = normalize_kaggle_username(args.kaggle_user) if args.kaggle_user else default_kaggle

    if args.non_interactive:
        return author, kaggle_user

    try:
        if not args.author:
            entered_author = input(f"Enter Author / Intern full name [default: {author}]: ").strip()
            if entered_author:
                author = entered_author
        if not args.kaggle_user:
            hint = f"default: @{kaggle_user}" if kaggle_user else "press Enter to skip"
            entered_kaggle = input(f"Enter Kaggle username [{hint}]: ").strip()
            if entered_kaggle:
                kaggle_user = normalize_kaggle_username(entered_kaggle)
    except EOFError:
        pass

    return author, kaggle_user


def write_assignment_readme(
    readme_path: str, results: Dict[str, Any], author_name: str, kaggle_user: Optional[str]
) -> str:
    """Writes Internship_Assignment_01/README.md strictly matching Section 7."""
    meta = results["metadata"]
    ma = results["module_a"]
    mc = results["module_c"]
    mg = results["module_g"]
    mh = results["module_h"]

    content = f"""# Assignment 01: End-to-End Data Acquisition, Data Cleaning, Exploratory Data Analysis & Machine Learning Readiness

**Author:** {author_name}  
**Kaggle Profile:** {f'https://www.kaggle.com/{kaggle_user}' if kaggle_user else 'N/A'}  
**Dataset:** [{meta['title']}]({meta['kaggle_url']})  
**Original Authors:** {meta['uploader']}  
**License:** {meta['license']}  
**Download Date:** {meta['download_date']}  

---

## Folder Structure

```text
Internship_Assignment_01/
├── Dataset/
│   ├── Original_Dataset.csv                  # Immutable raw Kaggle dataset ({ma['shape'][0]:,} x {ma['shape'][1]})
│   └── Cleaned_Dataset.csv                   # Deduplicated & cleaned dataset ({mc['after_dedupe_shape'][0]:,} x {mc['after_dedupe_shape'][1]})
├── Notebook/
│   └── Complete_EDA_and_Data_Engineering.ipynb  # Executed notebook covering Q1-Q48
├── Visualizations/
│   ├── 00_workflow_diagram.png               # Q43 end-to-end workflow diagram
│   ├── 01_missing_values_audit.png
│   ├── 02_univariate_numerical_histograms.png
│   ├── 03_univariate_numerical_boxplots.png
│   ├── 04_categorical_frequencies.png
│   ├── 05_count_plot_cancellation_by_segment.png
│   ├── 06_bivariate_relationships.png
│   ├── 07_correlation_heatmap.png
│   ├── 08_multivariate_facet_analysis.png
│   ├── 09_outlier_iqr_before_after.png
│   ├── 10_cleaning_before_after_comparison.png
│   ├── 11_feature_importance_selection.png
│   └── 12_baseline_model_confusion_roc.png
├── Report/
│   └── Final_Technical_Report.pdf            # Concise technical report in PDF format
└── README.md
```

---

## Environment Requirements

- **Python:** {mh['python_version']}
- **Core Libraries:** `pandas=={mh['pandas_version']}`, `numpy=={mh['numpy_version']}`, `scikit-learn=={mh['sklearn_version']}`, `matplotlib=={mh['matplotlib_version']}`, `seaborn=={mh['seaborn_version']}`, `scipy=={mh['scipy_version']}`

Install dependencies:
```bash
pip install pandas numpy scikit-learn matplotlib seaborn scipy
```

---

## Execution Instructions

1. Ensure `Dataset/Original_Dataset.csv` is present in the `Dataset/` directory.
2. Open `Notebook/Complete_EDA_and_Data_Engineering.ipynb` in **Jupyter Notebook**, **JupyterLab**, **VS Code**, or **Google Colab**.
3. Execute all cells sequentially from top to bottom (**Kernel → Restart & Run All**). This reproduces all data quality checks, generates `Dataset/Cleaned_Dataset.csv`, displays all 10+ visualizations, and evaluates the baseline ML models.

---

## Baseline Model Summary (Leakage-Safe Test Evaluation)

```text
{mg['eval_table'].to_string(index=False)}
```
"""
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(content)
    logger.info(f"Wrote assignment README: {readme_path}")
    return readme_path


def parse_args() -> argparse.Namespace:
    default_out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Internship_Assignment_01"))
    parser = argparse.ArgumentParser(description="End-to-End Assignment 01 (EDA & Data Engineering) Automation")
    parser.add_argument("--output-root", default=default_out, help="Target assignment folder path")
    parser.add_argument("--author", default=None, help="Explicit author display name")
    parser.add_argument("--kaggle-user", default=None, help="Explicit Kaggle username")
    parser.add_argument("-y", "--non-interactive", action="store_true", help="Skip interactive prompts")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    default_author, default_kaggle = detect_default_profile_identity()
    author_name, kaggle_user = prompt_user_identity(default_author, default_kaggle, args)

    out_root = os.path.abspath(args.output_root)
    dataset_dir = os.path.join(out_root, "Dataset")
    notebook_path = os.path.join(out_root, "Notebook", "Complete_EDA_and_Data_Engineering.ipynb")
    viz_dir = os.path.join(out_root, "Visualizations")
    pdf_path = os.path.join(out_root, "Report", "Final_Technical_Report.pdf")
    readme_path = os.path.join(out_root, "README.md")

    logger.info(f"Starting Assignment 01 Automation | Author: {author_name} | Kaggle: @{kaggle_user or 'none'}")

    acq = KaggleDatasetManager(dataset_dir).acquire()
    pipeline = HotelBookingEDAPipeline(
        df_raw=acq["df"],
        metadata=acq["metadata"],
        viz_dir=viz_dir,
        cleaned_csv_path=os.path.join(dataset_dir, "Cleaned_Dataset.csv"),
    )
    results = pipeline.run_all()

    ExecutedNotebookBuilder(notebook_path=notebook_path).build_and_save(
        metadata=acq["metadata"], author_name=author_name
    )
    TechnicalPDFReportBuilder(
        pdf_path=pdf_path, author_name=author_name, kaggle_user=kaggle_user
    ).build(results=results)
    write_assignment_readme(readme_path, results, author_name, kaggle_user)

    logger.info(f"ALL DELIVERABLES READY AT: {out_root}")


if __name__ == "__main__":
    main()
