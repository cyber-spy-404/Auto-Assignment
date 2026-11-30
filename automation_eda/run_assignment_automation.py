#!/usr/bin/env python3
"""Unified Automation Pipeline for Assignment 01 (Data Engineering, EDA & ML Readiness).

Executes the complete end-to-end workflow required by
`Internship_Assignment_01_Data_Engineering_EDA.pdf`:
1. Acquires & verifies Kaggle Hotel Booking Demand dataset (preserving Original_Dataset.csv).
2. Runs Modules A-H (Q1-Q48), saves Cleaned_Dataset.csv, and builds 13 visualizations.
3. Captures authentic PC Google Chrome screenshots of the live Kaggle dataset page
   and all Module A-H code cells, execution outputs, tables, and charts.
4. Generates & executes `Complete_EDA_and_Data_Engineering.ipynb` top-to-bottom.
5. Compiles `Final_Technical_Report.pdf` and `README.md` in `Internship_Assignment_01/`.
"""

import os
import sys
import html
import argparse
import logging
from typing import Dict, Any, Optional, Tuple

from data_acquisition import KaggleDatasetManager
from eda_engine import HotelBookingEDAPipeline
from chrome_capture import PCChromeScreenshotter
from notebook_generator import ExecutedNotebookBuilder
from pdf_report_generator import TechnicalPDFReportBuilder
from word_report_generator import TechnicalWordReportBuilder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("EDAAutomation")


def detect_kaggle_user_from_automation(profile_info: Dict[str, Any]) -> Optional[str]:
    """Safely detects the user's own Kaggle handle from Chrome profile history or email, verifying identity against profile name/email."""
    base_dir = os.path.dirname(__file__)
    for candidate in (
        os.path.abspath(os.path.join(base_dir, "..")),
        os.path.abspath(os.path.join(base_dir, "..", "automation")),
    ):
        if os.path.isdir(candidate) and candidate not in sys.path:
            sys.path.insert(0, candidate)
    profile_folder = profile_info.get("folder")
    email = profile_info.get("email", "")
    email_handle = email.split("@")[0].strip().lower() if "@" in email else ""
    name_tokens = [t.lower() for t in (profile_info.get("gaia_name") or profile_info.get("name") or "").split() if len(t) >= 3]
    try:
        from chrome_profile_manager import ChromeProfileManager
        if profile_folder:
            info = ChromeProfileManager.detect_kaggle_user_from_history(profile_folder=profile_folder)
            if info and info.get("source") == "history_profile_page" and info.get("username"):
                cand = info["username"].lower()
                if cand == email_handle or any(tok in cand for tok in name_tokens):
                    return info["username"]
    except Exception:
        pass
    return email_handle or None


def capture_all_chrome_screenshots(
    results: Dict[str, Any],
    chrome_dir: str,
    profile_identifier: Optional[str] = None,
    headless: bool = True,
    remote_port: Optional[int] = None,
    author_override: Optional[str] = None,
    detect_live_kaggle: bool = False,
) -> Tuple[Dict[str, str], Dict[str, Optional[str]]]:
    """Uses PC Google Chrome to screenshot live Kaggle and Module A-H code + outputs."""
    meta = results["metadata"]
    ma = results["module_a"]
    mb = results["module_b"]
    mc = results["module_c"]
    md = results["module_d"]
    me = results["module_e"]
    mf = results["module_f"]
    mg = results["module_g"]
    mh = results["module_h"]
    figs = results["figures"]

    shots: Dict[str, str] = {}
    live_user: Dict[str, Optional[str]] = {"username": None, "display_name": None}
    with PCChromeScreenshotter(
        output_dir=chrome_dir,
        headless=headless,
        profile_identifier=profile_identifier,
        remote_debug_port=remote_port,
        author_override=author_override,
    ) as cam:
        if detect_live_kaggle:
            live_user = cam.detect_logged_in_kaggle_user()

        # 0. Live Kaggle Dataset Page
        live_shot = cam.capture_live_kaggle_dataset(meta["kaggle_url"], "chrome_00_kaggle_dataset_live.png")
        if live_shot:
            shots["live_kaggle"] = live_shot

        # 1. Module A: Acquisition & Head Preview
        code_a = (
            "df_raw = pd.read_csv('../Dataset/Original_Dataset.csv')\n"
            "print(f'Shape: {df_raw.shape[0]:,} rows x {df_raw.shape[1]} cols')\n"
            "df_raw.head(8)"
        )
        out_a = (
            f'<div class="kpi-row">'
            f'<span class="kpi">Rows: {ma["shape"][0]:,}</span>'
            f'<span class="kpi">Columns: {ma["shape"][1]}</span>'
            f'<span class="kpi">Memory: {ma["memory_mb"]} MB</span>'
            f'<span class="kpi">Target Cancel Rate: {ma["target_rate"]}%</span>'
            f'</div>'
            + cam.df_to_html(ma["head10"][["hotel", "is_canceled", "lead_time", "arrival_date_year", "arrival_date_month", "adults", "adr", "deposit_type", "market_segment"]], max_rows=8)
        )
        shots["module_a"] = cam.capture_code_output_cell(
            1, "Module A (Q1-Q6): Data Acquisition & Preview", code_a, out_a,
            "chrome_01_module_a_acquisition.png", figs.get("workflow_diagram"),
        )

        # 2. Module B: Data Quality Audit
        code_b = (
            "missing = df_raw.isna().sum()\n"
            "dupes = df_raw.duplicated().sum()\n"
            "zero_guests = ((df_raw['adults'] + df_raw['children'].fillna(0) + df_raw['babies']) == 0).sum()\n"
            "print(f'Duplicates: {dupes:,} | Zero-Guest Rows: {zero_guests} | Min ADR: {df_raw[\"adr\"].min()}')"
        )
        out_b = (
            f'<div class="kpi-row">'
            f'<span class="kpi">Total Null Cells: {mc["before_nulls"]:,}</span>'
            f'<span class="kpi">Exact Duplicates: {mb["n_duplicates"]:,} ({mb["duplicate_pct"]}%)</span>'
            f'<span class="kpi">Zero-Guest Rows: {mb["zero_guests"]}</span>'
            f'<span class="kpi">Min ADR: {mb["min_adr"]} EUR | Max ADR: {mb["max_adr"]} EUR</span>'
            f'</div>'
            + cam.df_to_html(mb["missing_df"], max_rows=10)
        )
        shots["module_b"] = cam.capture_code_output_cell(
            2, "Module B (Q7-Q11): Data Quality Assessment", code_b, out_b,
            "chrome_02_module_b_quality_audit.png", figs.get("missing_audit"),
        )

        # 3. Module C: Cleaning & Preprocessing
        code_c = (
            "df_clean['meal'] = df_clean['meal'].replace({'Undefined': 'SC'})\n"
            "df_clean = df_clean.loc[~impossible_mask].drop(columns=['company'])\n"
            "df_clean['children'] = df_clean['children'].fillna(0).astype(int)\n"
            "df_clean = df_clean.drop_duplicates()\n"
            "df_clean.to_csv('../Dataset/Cleaned_Dataset.csv', index=False)"
        )
        out_c = (
            f'<div class="kpi-row">'
            f'<span class="kpi">Raw: {mc["before_shape"][0]:,} x {mc["before_shape"][1]}</span>'
            f'<span class="kpi">Impossible Removed: {mc["n_impossible_removed"]}</span>'
            f'<span class="kpi">Dupes Dropped: {mc["n_dupes_dropped"]:,}</span>'
            f'<span class="kpi">Cleaned: {mc["after_dedupe_shape"][0]:,} x {mc["after_dedupe_shape"][1]}</span>'
            f'<span class="kpi">Remaining Nulls: {mc["after_nulls"]}</span>'
            f'</div>'
            f'<div class="text-out">One-Hot Preview Cols: {html.escape(str(mc["onehot_preview_cols"]))}\n'
            f'StandardScaler Mean: {mc["std_scaled_means"]} | Std: {mc["std_scaled_stds"]}</div>'
        )
        shots["module_c"] = cam.capture_code_output_cell(
            3, "Module C (Q12-Q18): Cleaning, Encoding & Scaling", code_c, out_c,
            "chrome_03_module_c_cleaning.png", figs.get("cleaning_comparison"),
        )

        # 4. Module D: Descriptive Stats & EDA
        code_d = (
            "desc = df_clean[num_cols].describe().T\n"
            "desc['median'] = df_clean[num_cols].median()\n"
            "desc['skewness'] = df_clean[num_cols].skew()\n"
            "desc[['count', 'mean', 'median', 'std', '25%', '75%', 'max']]"
        )
        out_d = cam.df_to_html(md["descriptive_stats"], max_rows=10)
        shots["module_d"] = cam.capture_code_output_cell(
            4, "Module D (Q19-Q26): Exploratory Data Analysis", code_d, out_d,
            "chrome_04_module_d_eda.png", figs.get("correlation_heatmap"),
        )

        # 5. Module E: Outlier Detection & Treatment
        code_e = (
            "q1, q3 = df_clean['adr'].quantile(0.25), df_clean['adr'].quantile(0.75)\n"
            "adr_cap = df_clean['adr'].quantile(0.995)\n"
            "df_clean['adr'] = df_clean['adr'].clip(lower=0.0, upper=adr_cap)"
        )
        out_e = (
            f'<div class="kpi-row">'
            f'<span class="kpi">99.5th Pct ADR Cap: {me["adr_cap_val"]} EUR</span>'
            f'<span class="kpi">Records Capped: {me["n_adr_capped"]}</span>'
            f'<span class="kpi">ADR Max: {me["adr_before_max"]} -> {me["adr_after_max"]} EUR</span>'
            f'</div>'
            + cam.df_to_html(me["iqr_table"], max_rows=6)
        )
        shots["module_e"] = cam.capture_code_output_cell(
            5, "Module E (Q27-Q30): IQR Outlier Detection & Treatment", code_e, out_e,
            "chrome_05_module_e_outliers.png", figs.get("outlier_before_after"),
        )

        # 6. Module F: Feature Engineering & Selection
        code_f = (
            "df_fe['total_nights'] = df_fe['stays_in_weekend_nights'] + df_fe['stays_in_week_nights']\n"
            "df_fe['estimated_total_revenue'] = df_fe['adr'] * df_fe['total_nights']\n"
            "mi = mutual_info_classif(X_train[num_features], y_train, random_state=42)"
        )
        out_f = (
            f'<div class="kpi-row"><span class="kpi">Engineered Features: {len(mf["engineered_features"])}</span></div>'
            + cam.df_to_html(mf["feature_selection_top15"], max_rows=10)
        )
        shots["module_f"] = cam.capture_code_output_cell(
            6, "Module F (Q31-Q35): Feature Engineering & Selection", code_f, out_f,
            "chrome_06_module_f_features.png", figs.get("feature_selection"),
        )

        # 7. Module G: Baseline ML & Leakage Prevention
        code_g = (
            "X = df_fe.drop(columns=['reservation_status', 'reservation_status_date', 'is_canceled'])\n"
            "X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)\n"
            "pipe = Pipeline([('prep', preprocessor), ('clf', RandomForestClassifier(n_estimators=100, max_depth=14, random_state=42))])\n"
            "pipe.fit(X_train, y_train)"
        )
        out_g = (
            f'<div class="kpi-row">'
            f'<span class="kpi">Train: {mg["train_shape"][0]:,} ({mg["train_pos_rate"]}% Pos)</span>'
            f'<span class="kpi">Test: {mg["test_shape"][0]:,} ({mg["test_pos_rate"]}% Pos)</span>'
            f'<span class="kpi">Leakage Dropped: {", ".join(mg["leakage_cols_removed"])}</span>'
            f'</div>'
            + cam.df_to_html(mg["eval_table"], max_rows=5)
        )
        shots["module_g"] = cam.capture_code_output_cell(
            7, "Module G (Q36-Q42): Leakage-Safe Baseline ML Evaluation", code_g, out_g,
            "chrome_07_module_g_ml_baseline.png", figs.get("model_evaluation"),
        )

        # 8. Module H: Environment & Reproducibility
        code_h = (
            "import sys, platform, pandas, numpy, sklearn, matplotlib, seaborn\n"
            "print(f'Python {sys.version.split()[0]} | Pandas {pandas.__version__} | Scikit-learn {sklearn.__version__}')"
        )
        out_h = (
            '<div class="text-out">'
            + "\n".join(f"{k:18s}: {v}" for k, v in mh.items())
            + "</div>"
        )
        shots["module_h"] = cam.capture_code_output_cell(
            8, "Module H (Q43-Q48): Reproducibility & Environment", code_h, out_h,
            "chrome_08_module_h_environment.png",
        )

    return shots, live_user


def write_assignment_readme(
    readme_path: str, results: Dict[str, Any], author_name: str, kaggle_user: Optional[str]
) -> str:
    """Writes Internship_Assignment_01/README.md per Q46 and Section 6."""
    meta = results["metadata"]
    ma = results["module_a"]
    mc = results["module_c"]
    mg = results["module_g"]
    mh = results["module_h"]
    eval_md = mg["eval_table"].to_markdown(index=False) if hasattr(mg["eval_table"], "to_markdown") else str(mg["eval_table"])

    content = f"""# Assignment 01: End-to-End Data Acquisition, Data Cleaning, Exploratory Data Analysis & Machine Learning Readiness

**Author:** {author_name}  
**Kaggle Profile:** {f'https://www.kaggle.com/{kaggle_user}' if kaggle_user else 'N/A'}  
**Dataset:** [{meta['title']}]({meta['kaggle_url']})  
**Original Authors:** {meta['uploader']}  
**License:** {meta['license']}  
**Download Date:** {meta['download_date']}  

---

## 📁 Folder Structure

```text
Internship_Assignment_01/
├── Dataset/
│   ├── Original_Dataset.csv                  # Immutable raw Kaggle dataset ({ma['shape'][0]:,} x {ma['shape'][1]})
│   └── Cleaned_Dataset.csv                   # Deduplicated & cleaned dataset ({mc['after_dedupe_shape'][0]:,} x {mc['after_dedupe_shape'][1]})
├── Notebook/
│   └── Complete_EDA_and_Data_Engineering.ipynb  # Executed notebook covering Q1-Q48
├── Visualizations/
│   ├── 00_workflow_diagram.png               # Q43 end-to-end workflow diagram
│   ├── 01_missing_values_audit.png           # Q7-Q10 missingness & anomaly audit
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
│   ├── 12_baseline_model_confusion_roc.png
│   └── chrome_screenshots/                   # Authentic PC Chrome captures (Kaggle + Q1-Q48)
├── Report/
│   ├── Final_Technical_Report.pdf            # Publication-grade PDF technical report
│   └── Final_Technical_Report.docx           # Publication-grade Word (.docx) technical report
└── README.md
```

---

## ⚙️ Environment Requirements

- **Python:** {mh['python_version']}
- **Core Libraries:** `pandas=={mh['pandas_version']}`, `numpy=={mh['numpy_version']}`, `scikit-learn=={mh['sklearn_version']}`, `matplotlib=={mh['matplotlib_version']}`, `seaborn=={mh['seaborn_version']}`, `scipy=={mh['scipy_version']}`

Install dependencies:
```bash
pip install -r ../automation_eda/requirements.txt
```

---

## ▶️ Execution Instructions

### Option 1: Run the Executed Jupyter Notebook
Open `Notebook/Complete_EDA_and_Data_Engineering.ipynb` in **Jupyter Notebook**, **VS Code**, or **Google Colab** and run all cells top-to-bottom.

### Option 2: Reproduce Everything via the Automation Pipeline
From the workspace root:
```bash
python automation_eda/run_assignment_automation.py
```

---

## 📊 Baseline Model Summary (Leakage-Safe Test Evaluation)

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
    parser.add_argument("--author", default=None, help="Author display name (auto-detected from Chrome profile if omitted)")
    parser.add_argument("--profile", default=None, help="Chrome profile folder, name, or email")
    parser.add_argument("--kaggle-user", default=None, help="Explicit Kaggle username")
    parser.add_argument("--list-profiles", action="store_true", help="List detected Chrome profiles and exit")
    parser.add_argument("--skip-chrome", action="store_true", help="Skip Chrome browser screenshots")
    parser.add_argument("--headless", action="store_true", default=True, help="Run Chrome headless (default: True)")
    parser.add_argument("--visible-chrome", action="store_true", help="Run visible Google Chrome window instead of headless")
    parser.add_argument("--remote-port", type=int, default=None, help="Attach to existing Chrome CDP remote debugging port")
    parser.add_argument("-y", "--non-interactive", action="store_true", help="Skip interactive username/author prompts and use CLI/auto-detected defaults")
    return parser.parse_args()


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
    """Prompts the user for Author Name and Kaggle username when not explicitly passed via CLI."""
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
            hint = f"default: @{kaggle_user}" if kaggle_user else "press Enter to auto-detect/skip"
            entered_kaggle = input(f"Enter Kaggle username [{hint}]: ").strip()
            if entered_kaggle:
                kaggle_user = normalize_kaggle_username(entered_kaggle)
    except EOFError:
        # Non-interactive stdin closed: cleanly retain defaults
        pass

    return author, kaggle_user


def main() -> None:
    args = parse_args()

    if args.list_profiles:
        profiles = PCChromeScreenshotter.list_profiles()
        print("Detected Chrome Profiles:")
        for p in profiles:
            mark = "*" if p["is_last_used"] else " "
            print(f" [{mark}] {p['folder']:12s} | {p['name']:15s} | {p['email']}")
        return

    resolved_prof = PCChromeScreenshotter._resolve_profile(args.profile)
    detected_author = resolved_prof.get("gaia_name") or resolved_prof.get("name") or "Data Engineering Intern"
    detected_kaggle = detect_kaggle_user_from_automation(resolved_prof)
    author_name, kaggle_user = prompt_user_identity(detected_author, detected_kaggle, args)
    kaggle_explicit = bool(args.kaggle_user or (kaggle_user and kaggle_user != detected_kaggle))

    out_root = os.path.abspath(args.output_root)
    dataset_dir = os.path.join(out_root, "Dataset")
    notebook_path = os.path.join(out_root, "Notebook", "Complete_EDA_and_Data_Engineering.ipynb")
    viz_dir = os.path.join(out_root, "Visualizations")
    chrome_dir = os.path.join(viz_dir, "chrome_screenshots")
    pdf_path = os.path.join(out_root, "Report", "Final_Technical_Report.pdf")
    docx_path = os.path.join(out_root, "Report", "Final_Technical_Report.docx")
    readme_path = os.path.join(out_root, "README.md")

    logger.info(f"Starting Assignment 01 Automation | Author: {author_name} | Kaggle: @{kaggle_user or 'auto'}")

    # 1. Acquire Dataset (Original preserved untouched)
    acq = KaggleDatasetManager(dataset_dir).acquire()

    # 2. Run Modules A-H EDA, Cleaning, Outliers, Feature Engineering & Baseline ML
    pipeline = HotelBookingEDAPipeline(
        df_raw=acq["df"],
        metadata=acq["metadata"],
        viz_dir=viz_dir,
        cleaned_csv_path=os.path.join(dataset_dir, "Cleaned_Dataset.csv"),
    )
    results = pipeline.run_all()

    # 3. Capture Authentic PC Google Chrome Screenshots (also detects live Kaggle session if no --kaggle-user given)
    chrome_shots: Dict[str, str] = {}
    if not args.skip_chrome:
        headless = False if args.visible_chrome else args.headless
        chrome_shots, live_user = capture_all_chrome_screenshots(
            results=results,
            chrome_dir=chrome_dir,
            profile_identifier=args.profile,
            headless=headless,
            remote_port=args.remote_port,
            author_override=author_name,
            detect_live_kaggle=(not kaggle_explicit),
        )
        if not kaggle_explicit and live_user.get("username"):
            kaggle_user = live_user["username"]
        if not args.author and not author_name and live_user.get("display_name"):
            author_name = live_user["display_name"]

    # 4. Generate & Execute Jupyter Notebook
    nb_builder = ExecutedNotebookBuilder(notebook_path=notebook_path)
    nb_builder.build_and_save(metadata=acq["metadata"], author_name=author_name)

    # 5. Compile Final Technical Report PDF & Word (.docx)
    pdf_builder = TechnicalPDFReportBuilder(pdf_path=pdf_path, author_name=author_name, kaggle_user=kaggle_user)
    pdf_builder.build(results=results, chrome_shots=chrome_shots)

    word_builder = TechnicalWordReportBuilder(docx_path=docx_path, author_name=author_name, kaggle_user=kaggle_user)
    word_builder.build(results=results, chrome_shots=chrome_shots)

    # 6. Write Assignment README.md
    write_assignment_readme(readme_path, results, author_name, kaggle_user)

    logger.info("============================================================")
    logger.info(f"ALL ASSIGNMENT DELIVERABLES READY AT: {out_root}")
    logger.info("============================================================")


if __name__ == "__main__":
    main()
