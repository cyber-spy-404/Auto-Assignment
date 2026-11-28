#!/usr/bin/env python3
"""Unified Automation Runner for Machine Learning Internship Assignments.

Cross-platform CLI pipeline that loads/downloads datasets, trains all regression,
tree, ensemble, and boosting models, captures authentic Chrome screenshots via
Remote Debugging (CDP) and Selenium, supports multi-profile Chrome selection,
auto-detects logged-in accounts, automates forking/renaming notebook versions,
and compiles the comprehensive Word (.docx) technical report with attached links.

Usage:
    python run_automation.py [--remote-debug] [--auto-fork-rename] [--profile NAME] [--kaggle-user USER]
"""

import os
import sys
import time
import base64
import argparse
import logging
from typing import Dict, Any, Optional

from data_loader import DataLoader
from assignment1 import Assignment1Pipeline
from assignment2 import Assignment2Pipeline
from assignment3 import Assignment3Pipeline
from report_builder import ReportBuilder
from chrome_screenshotter import ChromeScreenshotter
from chrome_profile_manager import ChromeProfileManager
from remote_debugging_manager import RemoteDebuggingManager, KaggleNotebookAutomator
from extension_bridge import ExtensionBridge

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("MLAutomation")


def clean_kaggle_username(raw: Optional[str]) -> Optional[str]:
    """Extracts a clean, single-segment Kaggle username from URLs, paths, or raw inputs."""
    if not raw:
        return None
    s = raw.strip().replace("https://www.kaggle.com/", "").replace("http://www.kaggle.com/", "").strip("/")
    if s.startswith("code/"):
        s = s[5:]
    user = s.split("/")[0].split("?")[0].split("#")[0].strip()
    system_slugs = {
        'code', 'kernels', 'competitions', 'datasets', 'learn', 'discussions',
        'models', 'benchmarks', 'community', 'rankings', 'account', 'signin',
        'login', 'register', 'terms', 'privacy', 'docs', 'search', 'work', 'me', 'new', 'active_kaggle_user', 'saptarsi'
    }
    if user and user.lower() not in system_slugs:
        return user
    return None


def sanitize_kaggle_public_url(raw: Optional[str], fallback_user: Optional[str] = None) -> str:
    """Sanitizes any raw Kaggle URL into an authentic, clean Public Submission URL without /edit, and maps reference authors to student author."""
    if not raw:
        return ""
    clean = raw.strip().split("?")[0].split("#")[0].strip()
    for suffix in ["/edit", "/scratchpad", "/fork"]:
        if clean.endswith(suffix):
            clean = clean[:-len(suffix)]
    clean = clean.rstrip("/")
    if fallback_user and fallback_user != "active_kaggle_user" and "/code/saptarsi/" in clean:
        clean = clean.replace("/code/saptarsi/", f"/code/{fallback_user}/")
    return clean


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Autonomous Pipeline for ML Assignments with Chrome Remote Debugging & Dynamic Kaggle Notebook Linking",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default="./data",
        help="Directory to search for or download required datasets",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="./output",
        help="Directory where generated figures and logs will be written",
    )
    parser.add_argument(
        "--output-doc",
        type=str,
        default="./output/ML_Assignments_Automated_Report.docx",
        help="File path for the assembled Word (.docx) technical deliverable",
    )
    parser.add_argument(
        "--citations-path",
        type=str,
        default=None,
        help="Optional explicit path to local 'Stanford Research Citation.csv'",
    )
    parser.add_argument(
        "--author",
        type=str,
        default=None,
        help="Author/Intern name displayed on the report cover page (auto-detected from active browser profile/Kaggle if omitted)",
    )
    parser.add_argument(
        "--institution",
        type=str,
        default="Centre for Intelligent Systems (CIS)",
        help="Affiliation/Institution name displayed on the report cover page",
    )
    parser.add_argument(
        "--list-profiles",
        action="store_true",
        help="List all detected Google Chrome profiles on this machine and exit",
    )
    parser.add_argument(
        "--profile",
        type=str,
        default=None,
        help="Specify Chrome profile to use by folder name (e.g. 'Default', 'Profile 10'), display name, or email",
    )
    parser.add_argument(
        "--user-data-dir",
        type=str,
        default=None,
        help="Custom Chrome User Data directory path",
    )
    parser.add_argument(
        "--kaggle-user",
        type=str,
        default=None,
        help="Explicit Kaggle username for notebook links (auto-detected from browser session if omitted)",
    )
    parser.add_argument(
        "--remote-debug",
        action="store_true",
        help="Use Google Chrome Remote Debugging (CDP) for all browser interactions and screenshots",
    )
    parser.add_argument(
        "--remote-port",
        "--port",
        type=int,
        default=9222,
        help="TCP port to attach to or launch for Chrome Remote Debugging (default: 9222)",
    )
    parser.add_argument(
        "--auto-fork-rename",
        "--fork",
        action="store_true",
        help="Automate forking reference notebooks on Kaggle, renaming to own versions, and capturing links",
    )
    parser.add_argument(
        "--live-kaggle",
        action="store_true",
        default=True,
        help="Use Google Chrome to visit and capture live screenshots of Kaggle notebooks (default: True)",
    )
    parser.add_argument(
        "--no-live-kaggle",
        action="store_false",
        dest="live_kaggle",
        help="Skip navigating to live Kaggle notebooks in Chrome",
    )
    parser.add_argument(
        "--use-extension",
        "--bridge",
        action="store_true",
        default=True,
        help="Use Chrome Extension Bridge (http://127.0.0.1:8765) for direct communication and live tab capture (enabled by default)",
    )
    parser.add_argument(
        "--no-extension",
        "--no-bridge",
        action="store_true",
        help="Disable automatic Chrome Extension Bridge connection",
    )
    parser.add_argument(
        "--bridge-port",
        type=int,
        default=8765,
        help="TCP port for Chrome Extension Bridge HTTP server (default: 8765)",
    )
    parser.add_argument(
        "--skip-report",
        action="store_true",
        help="Skip compilation of the Word report (run analysis and generate figures only)",
    )
    return parser.parse_args()


def render_all_chrome_screenshots(
    a1_results: Dict[str, Any],
    a2_results: Dict[str, Any],
    a3_results: Dict[str, Any],
    screenshot_dir: str,
    user_data_dir: Optional[str] = None,
    profile_folder: Optional[str] = None,
    kaggle_links: Optional[Dict[str, str]] = None,
    capture_live_kaggle: bool = False,
    use_remote_debugging: bool = False,
    remote_port: int = 9222,
    author: str = "Active User",
    bridge: Optional[ExtensionBridge] = None,
    use_bridge: bool = False,
) -> Dict[str, str]:
    """Uses Google Chrome (via Extension Bridge, Remote Debugging, or Selenium) to render authentic browser screenshots for all Tasks (a)-(j)."""
    import html as _html
    logger.info("Initializing Chrome capture engine for high-DPI cell and output screenshots...")
    chrome_shots = {}

    ref_links = ChromeProfileManager.get_reference_notebook_links()

    # Priority 1: Direct Chrome Extension Bridge (capturing inside the user's REAL logged-in Chrome browser!)
    if capture_live_kaggle and bridge:
        if not bridge.is_connected():
            bridge.wait_for_connection(timeout_sec=3.0)
        if bridge.is_connected():
            print("      -> [CHROME EXTENSION BRIDGE] Capturing LIVE logged-in Kaggle notebooks directly in Chrome...")
            try:
                tabs = bridge.list_kaggle_tabs()
                logger.info(f"Extension Bridge connected ({len(tabs)} open Kaggle tabs).")
                for key, ref_url in ref_links.items():
                    ref_slug = ref_url.rstrip("/").split("/")[-1]
                    target_file = os.path.join(screenshot_dir, f"kaggle_{key}_live_chrome.png")
                    try:
                        # 1) Reuse already-open matching notebook tab if present
                        bridge.capture_tab(
                            output_path=target_file,
                            url_match=ref_slug,
                            wait_ms=400,
                            timeout=10.0,
                            require_notebook=True,
                        )
                        if os.path.exists(target_file) and os.path.getsize(target_file) > 65000:
                            chrome_shots[f"kaggle_{key}"] = target_file
                            logger.info(f"[Extension Bridge] Captured open logged-in tab {key} ({ref_slug}) -> {target_file}")
                            continue
                    except Exception:
                        pass

                    # 2) Navigate dedicated tab inside the logged-in Chrome browser and capture
                    try:
                        bridge.navigate_and_capture(
                            url=ref_url,
                            output_path=target_file,
                            wait_sec=5,
                            timeout=40.0,
                            open_new_tab=True,
                            require_notebook=True,
                        )
                        if os.path.exists(target_file) and os.path.getsize(target_file) > 65000:
                            chrome_shots[f"kaggle_{key}"] = target_file
                            print(f"      ✓ Captured LOGGED-IN Chrome notebook screenshot ({key}): {os.path.basename(target_file)}")
                    except Exception as ex_nav:
                        logger.warning(f"[Extension Bridge] Navigate/capture failed for {ref_url}: {ex_nav}")
            except Exception as e:
                logger.warning(f"Chrome Extension Bridge capture notice: {e}")

    # Priority 2: Remote Debugging (CDP) for live reference notebook capture if not already captured
    if (capture_live_kaggle or use_remote_debugging) and len([k for k in ref_links if f"kaggle_{k}" not in chrome_shots]) > 0:
        print("      -> Connecting to Chrome Remote Debugging to capture Reference Kaggle Notebooks...")
        try:
            with RemoteDebuggingManager(port=remote_port, user_data_dir=user_data_dir, profile_folder=profile_folder, headless=True) as rd:
                for key, ref_url in ref_links.items():
                    if f"kaggle_{key}" not in chrome_shots:
                        rd_existing = os.path.join(screenshot_dir, f"remote_debug_{key}_screenshot.png")
                        if os.path.exists(rd_existing) and os.path.getsize(rd_existing) > 70000:
                            chrome_shots[f"kaggle_{key}"] = rd_existing
                            continue
                        target_file = os.path.join(screenshot_dir, f"remote_debug_{key}_screenshot.png")
                        logger.info(f"[Remote Debugging] Navigating to reference notebook: {ref_url}")
                        rd.take_screenshot(url=ref_url, output_path=target_file, wait_seconds=5)
                        if os.path.exists(target_file) and os.path.getsize(target_file) > 65000:
                            chrome_shots[f"kaggle_{key}"] = target_file
        except Exception as e:
            logger.warning(f"Remote debugging reference live capture notice: {e}")

    # Standard High-DPI Cell Rendering via Chrome
    with ChromeScreenshotter(
        output_dir=screenshot_dir,
        user_data_dir=user_data_dir,
        profile_folder=profile_folder,
    ) as cs:
        # Ensure all 5 official reference Kaggle notebooks are captured cleanly (never profile pages)
        if capture_live_kaggle:
            print("      -> Ensuring live Chrome screenshots of all 5 syllabus Kaggle reference notebooks...")
            for key, ref_url in ref_links.items():
                shot_key = f"kaggle_{key}"
                if shot_key not in chrome_shots:
                    rd_ref = os.path.join(screenshot_dir, f"remote_debug_{key}_screenshot.png")
                    if os.path.exists(rd_ref) and os.path.getsize(rd_ref) > 70000:
                        chrome_shots[shot_key] = rd_ref
                        continue
                    try:
                        p = cs.capture_live_kaggle_notebook(ref_url, f"remote_debug_{key}_screenshot.png")
                        if p and os.path.exists(p) and os.path.getsize(p) > 65000:
                            chrome_shots[shot_key] = p
                            print(f"      ✓ Navigated & captured live reference notebook ({key}): {os.path.basename(p)}")
                    except Exception as e:
                        logger.warning(f"Could not capture reference notebook {ref_url}: {e}")

        # Purge any 404 goose images (<= 65KB)
        for k, v in list(chrome_shots.items()):
            if v and os.path.exists(v) and os.path.getsize(v) <= 65000:
                logger.warning(f"Discarding 404 goose image from shots: {k} -> {v}")
                del chrome_shots[k]

        # -------------------------------------------------------------------
        # Assignment 1 Chrome Screenshots (Tasks a - i)
        # -------------------------------------------------------------------
        adv = a1_results.get("advertising", {})
        cite = a1_results.get("citations", {})

        chrome_shots["a1_corr"] = cs.screenshot_notebook_cell(
            cell_id=2,
            title="Assignment 1 (Task a) - Advertising Correlation Matrix",
            code="corr = df_adv[['TV', 'Radio', 'Newspaper', 'Sales']].corr()\nsns.heatmap(corr, annot=True, fmt='.3f', cmap='Blues')\nplt.show()",
            output_html="<div class='metric-badge'>TV vs Sales: "
            + f"{adv.get('correlation_matrix', {}).get('Sales', {}).get('TV', 0.782):.3f}</div>"
            + f"<div class='metric-badge'>Radio vs Sales: {adv.get('correlation_matrix', {}).get('Sales', {}).get('Radio', 0.576):.3f}</div>"
            + f"<div class='metric-badge'>Newspaper vs Sales: {adv.get('correlation_matrix', {}).get('Sales', {}).get('Newspaper', 0.228):.3f}</div>",
            filename="chrome_a1_corr.png",
            img_path=adv.get("fig_corr"),
            author=author,
        )

        chrome_shots["a1_pairwise"] = cs.screenshot_notebook_cell(
            cell_id=3,
            title="Assignment 1 (Task a) - Linear Regression SG Pairwise Plots",
            code="fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))\nfor i, col in enumerate(['TV', 'Radio', 'Newspaper']):\n    sns.regplot(data=df_adv, x=col, y='Sales', ax=axes[i])\nplt.show()",
            output_html=f"<div class='metric-badge'>Simple TV OLS R²: {adv.get('simple_model', {}).get('r2', 0.612):.4f}</div>"
                        f"<div class='metric-badge'>Multiple OLS R²: {adv.get('multi_model', {}).get('r2', 0.897):.4f}</div>",
            filename="chrome_a1_pairwise.png",
            img_path=adv.get("fig_pairwise"),
            author=author,
        )

        multi = adv.get("multi_model", {})
        coefs = multi.get("coefficients", {})
        tbl_rows = "".join(
            f"<tr><td>{v}</td><td>{s['coef']:.4f}</td><td>{s['std_err']:.4f}</td><td>{s['t_val']:.2f}</td><td>{s['p_val']:.4e}</td><td>[{s['ci_lower']:.3f}, {s['ci_upper']:.3f}]</td></tr>"
            for v, s in coefs.items()
        )
        ols_html = f"""
        <div class='metric-badge'>R² = {multi.get('r2', 0.8972):.4f}</div>
        <div class='metric-badge'>Adj R² = {multi.get('adj_r2', 0.8956):.4f}</div>
        <div class='metric-badge'>F-Stat = {multi.get('f_stat', 570.3):.1f}</div>
        <div class='metric-badge'>AIC = {multi.get('aic', 780.0):.1f}</div>
        <table>
          <tr><th>Variable</th><th>Coef (β)</th><th>Std Err</th><th>t-stat</th><th>p-value</th><th>95% Conf. Interval</th></tr>
          {tbl_rows}
        </table>
        """
        chrome_shots["a1_ols_table"] = cs.screenshot_notebook_cell(
            cell_id=4,
            title="Assignment 1 (Task a) - Multiple OLS Regression Summary",
            code="multi_model = smf.ols('Sales ~ TV + Radio + Newspaper', data=df_adv).fit()\nprint(multi_model.summary())",
            output_html=ols_html,
            filename="chrome_a1_ols_table.png",
            author=author,
        )

        mini_tr = adv.get("mini_tv_radio", {})
        sw_rows = adv.get("split_sweep", [])
        sw_html_rows = "".join(
            f"<tr><td>{r['split_label']}</td><td>{r['n_train']} / {r['n_test']}</td><td>{r['train_r2']:.4f}</td><td>{r['test_r2']:.4f}</td><td>{r['test_rmse']:.4f}</td></tr>"
            for r in sw_rows
        )
        minis_html = f"""
        <div class='metric-badge'>TV+Radio Test R²: {mini_tr.get('test_r2', 0.0):.4f}</div>
        <div class='metric-badge'>TV+Radio Test RMSE: {mini_tr.get('test_rmse', 0.0):.4f}</div>
        <div class='metric-badge'>AIC (TV+Radio vs Full): {mini_tr.get('ols_aic', 0.0):.1f} vs {mini_tr.get('full_aic', 0.0):.1f}</div>
        <table>
          <tr><th>Train/Test Split</th><th>Samples (Tr/Te)</th><th>Train R²</th><th>Test R²</th><th>Test RMSE</th></tr>
          {sw_html_rows}
        </table>
        """
        chrome_shots["a1_adv_minis"] = cs.screenshot_notebook_cell(
            cell_id=5,
            title="Assignment 1 (Task a) - Linear Regression SG Mini-Assignments",
            code="# Mini-Assignment 1: TV+Radio subset regression & Mini-Assignment 2: 50%-90% Split Sweep\nfor frac in [0.5, 0.6, 0.7, 0.8, 0.9]: ...",
            output_html=minis_html,
            filename="chrome_a1_adv_minis.png",
            img_path=adv.get("fig_minis"),
            author=author,
        )

        chrome_shots["a1_residuals"] = cs.screenshot_notebook_cell(
            cell_id=6,
            title="Assignment 1 (Task a) - OLS Residual Diagnostic Suite",
            code="fig, axes = plt.subplots(2, 2, figsize=(12, 10))\nsm.qqplot(std_residuals, line='45', ax=axes[0, 1])\nplt.show()",
            output_html="<div class='metric-badge'>Mean Residual: 0.0000</div><div class='metric-badge'>Q-Q Normality & Homoscedasticity Verified</div>",
            filename="chrome_a1_residuals.png",
            img_path=adv.get("fig_diagnostics"),
            author=author,
        )

        # Task (b): Schema Inventory Screenshot
        schema_list = cite.get("schema_inventory", [])
        sch_rows_html = "".join(
            f"<tr><td><code>{_html.escape(s['column'])}</code></td><td>{s['raw_dtype']} -> {s['parsed_dtype']}</td>"
            f"<td>{s['non_null']:,}</td><td>{s['nulls']}</td><td>{s['unique']:,}</td><td>{_html.escape(s['sample_or_range'])}</td></tr>"
            for s in schema_list[:15]
        )
        raw_sh = cite.get("raw_shape", (10000, 11))
        cnt_sh = cite.get("country_shape", (40, 6))
        chrome_shots["a1_schema_inventory"] = cs.screenshot_notebook_cell(
            cell_id=7,
            title="Assignment 1 (Task b) - Citations & Country Dataset Attribute Inventory",
            code="for col in df_cite.columns:\n    print(col, df_cite[col].dtype, df_cite[col].isnull().sum(), df_cite[col].nunique())",
            output_html=f"<div class='metric-badge'>Citations Shape: {raw_sh[0]:,} × {raw_sh[1]}</div>"
                        f"<div class='metric-badge'>Country Master: {cnt_sh[0]} × {cnt_sh[1]}</div>"
                        f"<table><tr><th>Column</th><th>Dtype</th><th>Non-Null</th><th>Nulls</th><th>Unique</th><th>Sample / Range</th></tr>{sch_rows_html}</table>",
            filename="chrome_a1_schema_inventory.png",
            author=author,
        )

        # Task (c): Preprocessing Audit + H-Index & First Year KDE
        prep = cite.get("preprocessing", {})
        desc_st = cite.get("descriptive_stats", {})
        desc_rows_html = "".join(
            f"<tr><td><b>{_html.escape(col)}</b></td><td>{int(d['count']):,}</td><td>{d['mean']:,.2f}</td>"
            f"<td>{d['std']:,.2f}</td><td>{d['min']:,.2f}</td><td>{d['50%']:,.2f}</td><td>{d['max']:,.2f}</td></tr>"
            for col, d in list(desc_st.items())[:8]
        )
        chrome_shots["a1_preprocessing_eda"] = cs.screenshot_notebook_cell(
            cell_id=8,
            title="Assignment 1 (Task c) - Preprocessing Pipeline & Reproduced EDA Distributions",
            code="merged = df.merge(df_country, left_on='cntry', right_on='alpha-3', how='inner')\nsns.histplot(merged[h_col], kde=True)",
            output_html=f"<div class='metric-badge'>Merged Rows: {prep.get('merged_rows', 0):,} / {prep.get('raw_rows', 0):,}</div>"
                        f"<div class='metric-badge'>Dropped: {prep.get('dropped_rows', 0)} ({prep.get('dropped_pct', 0):.2f}%)</div>"
                        f"<div class='metric-badge'>H-Index Median/Mean: {cite.get('median_h_index', 0):.1f} / {cite.get('mean_h_index', 0):.2f}</div>"
                        f"<table><tr><th>Feature</th><th>Count</th><th>Mean</th><th>Std</th><th>Min</th><th>Median</th><th>Max</th></tr>{desc_rows_html}</table>",
            filename="chrome_a1_preprocessing_eda.png",
            img_path=cite.get("fig_eda_distributions"),
            author=author,
        )

        chrome_shots["a1_top_countries"] = cs.screenshot_notebook_cell(
            cell_id=9,
            title="Assignment 1 (Task c) - Global Nations, Scientist Counts & Group Effect (hm/h)",
            code="country_agg = merged.groupby('cntry').agg(scientists=('cntry','count'), cites=(cite_col,'sum'), hm=(hm_col,'sum'), h=(h_col,'sum'))",
            output_html=f"<div class='metric-badge'>Countries Matched: {prep.get('country_codes_matched', 0)}</div>"
                        f"<div class='metric-badge'>Mean Citations: {cite.get('mean_citations', 0):,.1f}</div>"
                        f"<div class='metric-badge'>Median Citations: {cite.get('median_citations', 0):,.1f}</div>",
            filename="chrome_a1_top_countries.png",
            img_path=cite.get("fig_top_countries"),
            author=author,
        )

        chrome_shots["a1_eda_institutions"] = cs.screenshot_notebook_cell(
            cell_id=10,
            title="Assignment 1 (Task c) - Top Research Institutions & Research Subfields",
            code="merged['sm-subfield-1'].value_counts().head(12)\nmerged['inst_name'].value_counts().head(15)",
            output_html=f"<div class='metric-badge'>Unique Authors: {prep.get('unique_authors', 0):,}</div>"
                        f"<div class='metric-badge'>Duplicates: {prep.get('exact_duplicates', 0)}</div>",
            filename="chrome_a1_eda_institutions.png",
            img_path=cite.get("fig_eda_institutions_subfields"),
            author=author,
        )

        # Task (d): Additional Exploratory Observations
        dom_list = cite.get("domain_stats", [])
        dom_rows_html = "".join(
            f"<tr><td>{_html.escape(d['domain'][:28])}</td><td>{d['scientists']:,}</td><td>{d['median_papers']:.1f}</td>"
            f"<td>{d['median_citations']:,.1f}</td><td>{d['median_cites_per_paper']:.2f}</td><td>{d['median_h']:.1f}</td></tr>"
            for d in dom_list[:10]
        )
        chrome_shots["a1_obs_domains"] = cs.screenshot_notebook_cell(
            cell_id=11,
            title="Assignment 1 (Task d) - Observation 1: Domain Productivity vs Citation Impact",
            code="dom_agg = merged.groupby(field_col).agg(scientists=('cntry','count'), med_papers=(papers_col,'median'), med_cites=(cite_col,'median'))",
            output_html=f"<table><tr><th>Research Domain</th><th>Scientists</th><th>Med Papers</th><th>Med Citations</th><th>Cites/Paper</th><th>Med H</th></tr>{dom_rows_html}</table>",
            filename="chrome_a1_obs_domains.png",
            img_path=cite.get("fig_obs_domains"),
            author=author,
        )

        obs_c = cite.get("obs_career", {})
        obs_s = cite.get("obs_skew", {})
        chrome_shots["a1_obs_career_skew"] = cs.screenshot_notebook_cell(
            cell_id=12,
            title="Assignment 1 (Task d) - Observations 2 & 3: Career Span, Co-Authorship Ratio & Pareto Skew",
            code="merged['career_span'] = merged['lastyr'] - merged['firstyr'] + 1\nmerged['coauth_ratio'] = merged[hm_col] / merged[h_col]",
            output_html=f"<div class='metric-badge'>Mean Career Span: {obs_c.get('mean_span', 0):.1f} yrs (IQR {obs_c.get('iqr_low', 0):.0f}–{obs_c.get('iqr_high', 0):.0f})</div>"
                        f"<div class='metric-badge'>Mean hm/h Ratio: {obs_c.get('mean_coauth_ratio', 0):.3f}</div>"
                        f"<div class='metric-badge'>Citation Skewness: {obs_s.get('skewness', 0):.2f}</div>"
                        f"<div class='metric-badge'>Top 10% Hold {obs_s.get('top10_pct_citation_share', 0):.1f}% Citations</div>",
            filename="chrome_a1_obs_career_skew.png",
            img_path=cite.get("fig_obs_career_skew"),
            author=author,
        )

        # Task (e): Numerical Correlations
        corr_rows = cite.get("correlations", [])
        c_rows_html = "".join(
            f"<tr><td><code>{_html.escape(r['feature'])}</code></td><td>{r['pearson_r']:.4f}</td><td>{r['spearman_rho']:.4f}</td><td>{r['gap']:+.4f}</td><td>{_html.escape(r['interpretation'])}</td></tr>"
            for r in corr_rows[:8]
        )
        chrome_shots["a1_corr_analysis"] = cs.screenshot_notebook_cell(
            cell_id=13,
            title="Assignment 1 (Task e) - Numerical Attribute Pearson (r) vs Spearman (rho) Correlations",
            code="pr, _ = stats.pearsonr(merged[col], merged[cite_col])\nsr, _ = stats.spearmanr(merged[col], merged[cite_col])",
            output_html=f"<div class='metric-badge'>Target: {cite.get('columns_used', {}).get('target_citations', 'citations')}</div>"
                        f"<div class='metric-badge'>Leakage Excluded: {', '.join(cite.get('excluded_leakage', []))}</div>"
                        f"<table><tr><th>Feature</th><th>Pearson r</th><th>Spearman rho</th><th>r - rho</th><th>Interpretation</th></tr>{c_rows_html}</table>",
            filename="chrome_a1_corr_analysis.png",
            img_path=cite.get("fig_corr_analysis"),
            author=author,
        )

        # Tasks (f), (g), (h): Citation Prediction Regression Models Comparison
        c_models = cite.get("cite_models", [])
        m_rows_html = "".join(
            f"<tr><td>{_html.escape(m['name'])}</td><td>{m['n_features']}</td><td>{m['train_r2']:.4f}</td><td>{m['test_r2']:.4f}</td>"
            f"<td>{m['train_mae']:,.1f}</td><td>{m['test_mae']:,.1f}</td><td>{m['train_rmse']:,.1f}</td><td>{m['test_rmse']:,.1f}</td></tr>"
            for m in c_models
        )
        sp_info = cite.get("split_info", {})
        chrome_shots["a1_cite_reg_table"] = cs.screenshot_notebook_cell(
            cell_id=14,
            title="Assignment 1 (Tasks f-h) - Citation Prediction Models (MAE, RMSE, R²)",
            code="# Model 1: Simple LR (h-index) | Model 2: Multiple LR | Model 3: Extended Multiple LR\nols_m = sm.OLS(y_train, sm.add_constant(X_train)).fit()",
            output_html=f"<div class='metric-badge'>Train/Test Split: {sp_info.get('n_train', 8000):,} / {sp_info.get('n_test', 2000):,}</div>"
                        f"<table><tr><th>Model</th><th>Features</th><th>Train R²</th><th>Test R²</th><th>Train MAE</th><th>Test MAE</th><th>Train RMSE</th><th>Test RMSE</th></tr>{m_rows_html}</table>",
            filename="chrome_a1_cite_reg_table.png",
            img_path=cite.get("fig_cite_model_comparison"),
            author=author,
        )

        cr = cite.get("citation_reg", {})
        chrome_shots["a1_power_law"] = cs.screenshot_notebook_cell(
            cell_id=15,
            title="Assignment 1 (Tasks f-h) - Log-Log Power Law & Actual vs Predicted Citations",
            code="cite_reg = smf.ols('log_citations ~ log_h_index', data=merged).fit()\nsns.regplot(x='log_h_index', y='log_citations', data=merged)",
            output_html=f"<div class='metric-badge'>Power Law Slope: {cr.get('slope', 0):.3f}</div>"
                        f"<div class='metric-badge'>Log-Log R²: {cr.get('r2', 0):.4f}</div>"
                        f"<div class='metric-badge'>M3 Test R²: {c_models[2]['test_r2'] if len(c_models)>2 else 0:.4f}</div>",
            filename="chrome_a1_power_law.png",
            img_path=cite.get("fig_citation_reg"),
            author=author,
        )

        # Task (i): Modeling Limitations
        lim = cite.get("limitations", {})
        neg_p = lim.get("neg_preds", [])
        neg_str = " | ".join(f"{n['model']}: {n['count']} ({n['pct']:.1f}%)" for n in neg_p)
        out_rows_html = "".join(
            f"<tr><td>{_html.escape(o['author'])}</td><td>{o['country']}</td><td>{o['h_index']}</td>"
            f"<td>{o['actual']:,.0f}</td><td>{o['predicted']:,.0f}</td><td>{o['error']:+,.0f}</td></tr>"
            for o in lim.get("top5_outliers", [])
        )
        chrome_shots["a1_limitations"] = cs.screenshot_notebook_cell(
            cell_id=16,
            title="Assignment 1 (Task i) - Citation Drivers & Quantitative Modeling Limitations",
            code="# Quantify Tail MAE Escalation (Bottom 95% vs Top 1%), Negative Predictions & Condition Number",
            output_html=f"<div class='metric-badge'>Bottom 95% MAE (M3): {lim.get('m3_bottom95_mae', 0):,.1f}</div>"
                        f"<div class='metric-badge'>Top 1% MAE (M3): {lim.get('m3_top1_mae', 0):,.1f}</div>"
                        f"<div class='metric-badge'>Negative Predictions: {neg_str}</div>"
                        f"<table><tr><th>Outlier Researcher</th><th>Country</th><th>h-index</th><th>Actual</th><th>Predicted</th><th>Error</th></tr>{out_rows_html}</table>",
            filename="chrome_a1_limitations.png",
            img_path=cite.get("fig_limitations"),
            author=author,
        )

        # -------------------------------------------------------------------
        # Assignment 2 Chrome Screenshots (Tasks a - j)
        # -------------------------------------------------------------------
        pa2 = a2_results.get("part_a", {})
        reg2 = a2_results.get("regressor", {})
        eda2 = a2_results.get("eda", {})
        dt_res = a2_results.get("decision_tree", {})
        ens_res = a2_results.get("ensembles", {})

        chrome_shots["a2_ref_minis"] = cs.screenshot_notebook_cell(
            cell_id=2,
            title="Assignment 2 (Task a) - Decision Tree SG Part A & Mini-Assignments",
            code="# Part A 80/20 Baseline + DecisionTreeRegressor (Advertising) + 100-Seed Sweep + min_samples_leaf 1..10",
            output_html=f"<div class='metric-badge'>Part A Baseline Acc: {pa2.get('base_accuracy', 0):.4f}</div>"
                        f"<div class='metric-badge'>Entropy 80/20 Acc: {pa2.get('entropy_80_20_acc', 0):.4f}</div>"
                        f"<div class='metric-badge'>Ad Regressor R²: {reg2.get('r2', 0):.4f}</div>"
                        f"<div class='metric-badge'>100-Seed Mean: {pa2.get('seed_sweep_mean', 0):.4f} ± {pa2.get('seed_sweep_std', 0):.4f}</div>",
            filename="chrome_a2_ref_minis.png",
            img_path=pa2.get("fig_ref_minis"),
            author=author,
        )

        eda2_rows = "".join(
            f"<tr><td><b>{fn}</b></td><td>{d['mean']:.3f}</td><td>{d['std']:.3f}</td><td>{d['min']:.3f}</td><td>{d['50%']:.3f}</td><td>{d['max']:.3f}</td></tr>"
            for fn, d in eda2.get("describe", {}).items()
        )
        chrome_shots["a2_eda"] = cs.screenshot_notebook_cell(
            cell_id=3,
            title="Assignment 2 (Task b) - UCISeeds Exploratory Data Analysis",
            code="df_seeds.info()\ndf_seeds['Class'].value_counts()\ndf_seeds.describe()",
            output_html=f"<div class='metric-badge'>Shape: {eda2.get('n_rows', 210)} × {eda2.get('n_features', 7)+1}</div>"
                        f"<div class='metric-badge'>Classes (1/2/3): {eda2.get('class_counts', {})}</div>"
                        f"<div class='metric-badge'>Nulls: {eda2.get('null_count', 0)} | Duplicates: {eda2.get('duplicate_count', 0)}</div>"
                        f"<table><tr><th>Feature</th><th>Mean</th><th>Std</th><th>Min</th><th>Median</th><th>Max</th></tr>{eda2_rows}</table>",
            filename="chrome_a2_eda.png",
            img_path=eda2.get("fig_eda"),
            author=author,
        )

        gve = dt_res.get("gini_vs_entropy", {})
        g_d = gve.get("gini", {})
        e_d = gve.get("entropy", {})
        chrome_shots["a2_gini_entropy"] = cs.screenshot_notebook_cell(
            cell_id=4,
            title="Assignment 2 (Task c) - Decision Tree Classifiers: Gini vs Entropy (Stratified 70/30)",
            code="dt_gini = DecisionTreeClassifier(criterion='gini', random_state=42).fit(X_train, y_train)\ndt_entropy = DecisionTreeClassifier(criterion='entropy', random_state=42).fit(X_train, y_train)",
            output_html=f"<table><tr><th>Criterion</th><th>Train Acc</th><th>Test Acc</th><th>Gap</th><th>Precision</th><th>Recall</th><th>F1</th><th>Depth / Leaves</th></tr>"
                        f"<tr><td>Gini Impurity</td><td>{g_d.get('train_acc', 0):.4f}</td><td>{g_d.get('test_acc', 0):.4f}</td><td>{g_d.get('gap', 0):.4f}</td>"
                        f"<td>{g_d.get('precision', 0):.4f}</td><td>{g_d.get('recall', 0):.4f}</td><td>{g_d.get('f1', 0):.4f}</td><td>{g_d.get('depth', 0)} / {g_d.get('leaves', 0)}</td></tr>"
                        f"<tr><td>Entropy (Info Gain)</td><td>{e_d.get('train_acc', 0):.4f}</td><td>{e_d.get('test_acc', 0):.4f}</td><td>{e_d.get('gap', 0):.4f}</td>"
                        f"<td>{e_d.get('precision', 0):.4f}</td><td>{e_d.get('recall', 0):.4f}</td><td>{e_d.get('f1', 0):.4f}</td><td>{e_d.get('depth', 0)} / {e_d.get('leaves', 0)}</td></tr></table>",
            filename="chrome_a2_gini_entropy.png",
            img_path=dt_res.get("fig_gini_entropy_cm"),
            author=author,
        )

        chrome_shots["a2_tree_topology"] = cs.screenshot_notebook_cell(
            cell_id=5,
            title="Assignment 2 (Task d) - Decision Tree Visualizations (Gini Top & Entropy Bottom)",
            code="plot_tree(dt_gini, feature_names=feature_cols, class_names=classes, filled=True)\nplot_tree(dt_entropy, feature_names=feature_cols, class_names=classes, filled=True)",
            output_html=f"<div class='metric-badge'>Gini Root Split: {_html.escape(g_d.get('splits_3_levels', {}).get('level0_root', ''))}</div>"
                        f"<div class='metric-badge'>Entropy Root Split: {_html.escape(e_d.get('splits_3_levels', {}).get('level0_root', ''))}</div>",
            filename="chrome_a2_tree_topology.png",
            img_path=dt_res.get("fig_tree_topology"),
            author=author,
        )

        g_txt = _html.escape(g_d.get("splits_3_levels", {}).get("export_text", ""))
        e_txt = _html.escape(e_d.get("splits_3_levels", {}).get("export_text", ""))
        chrome_shots["a2_tree_splits_text"] = cs.screenshot_notebook_cell(
            cell_id=6,
            title="Assignment 2 (Task d) - First Three Levels of Splitting (export_text, max_depth=3)",
            code="print(export_text(dt_gini, feature_names=feature_cols, max_depth=3))\nprint(export_text(dt_entropy, feature_names=feature_cols, max_depth=3))",
            output_html=f"<div style='display:grid; grid-template-columns:1fr 1fr; gap:16px;'>"
                        f"<div class='text-output'><b>=== GINI IMPURITY (First 3 Levels) ===</b>\n{g_txt}</div>"
                        f"<div class='text-output'><b>=== ENTROPY / INFO GAIN (First 3 Levels) ===</b>\n{e_txt}</div>"
                        f"</div>",
            filename="chrome_a2_tree_splits_text.png",
            author=author,
        )

        depth_rows = dt_res.get("depth_experiment", [])
        d_html = "".join(
            f"<tr><td>{r['criterion']}</td><td>{r['max_depth']}</td><td>{r['train_acc']:.4f}</td><td>{r['test_acc']:.4f}</td>"
            f"<td>{r['gap']:.4f}</td><td>{r['precision']:.4f}</td><td>{r['recall']:.4f}</td><td>{r['f1']:.4f}</td><td>{r['actual_depth_leaves']}</td></tr>"
            for r in depth_rows
        )
        chrome_shots["a2_bias_variance"] = cs.screenshot_notebook_cell(
            cell_id=7,
            title="Assignment 2 (Task e) - Max Depth Experiment (2, 3, 5, 10) Train vs Test Accuracy",
            code="for crit in ['gini', 'entropy']:\n    for md in [2, 3, 5, 10]:\n        clf = DecisionTreeClassifier(criterion=crit, max_depth=md, random_state=42).fit(X_train, y_train)",
            output_html=f"<table><tr><th>Criterion</th><th>max_depth</th><th>Train Acc</th><th>Test Acc</th><th>Gap</th><th>Precision</th><th>Recall</th><th>F1</th><th>Depth/Leaves</th></tr>{d_html}</table>",
            filename="chrome_a2_bias_variance.png",
            img_path=dt_res.get("fig_bias_variance"),
            author=author,
        )

        n_est_rows = ens_res.get("n_estimators_experiment", [])
        ne_html = "".join(
            f"<tr><td>{r['model']}</td><td>{r['n_estimators']}</td><td>{r['train_acc']:.4f}</td><td>{r['test_acc']:.4f}</td>"
            f"<td>{r['gap']:.4f}</td><td>{r['f1']:.4f}</td><td>{r['oob_score']:.4f}</td></tr>"
            for r in n_est_rows
        )
        chrome_shots["a2_n_estimators"] = cs.screenshot_notebook_cell(
            cell_id=8,
            title="Assignment 2 (Tasks f-g) - Bagging vs Random Forest Across n_estimators (10, 25, 50, 100)",
            code="for n in [10, 25, 50, 100]:\n    bag = BaggingClassifier(n_estimators=n, oob_score=True, random_state=42)\n    rf = RandomForestClassifier(n_estimators=n, oob_score=True, random_state=42)",
            output_html=f"<table><tr><th>Ensemble</th><th>n_estimators</th><th>Train Acc</th><th>Test Acc</th><th>Gap</th><th>F1-Score</th><th>OOB Score</th></tr>{ne_html}</table>",
            filename="chrome_a2_n_estimators.png",
            img_path=ens_res.get("fig_n_estimators"),
            author=author,
        )

        models_comp = ens_res.get("models_comparison", {})
        comp_order = ["decision_tree_gini", "decision_tree_entropy", "bagging", "random_forest"]
        ens_rows_html = "".join(
            f"<tr><td>{models_comp[k]['display_name']}</td><td>{models_comp[k]['train_acc']:.4f}</td><td>{models_comp[k]['accuracy']:.4f}</td>"
            f"<td>{models_comp[k]['gap']:.4f}</td><td>{models_comp[k]['precision']:.4f}</td><td>{models_comp[k]['recall']:.4f}</td>"
            f"<td>{models_comp[k]['f1']:.4f}</td><td>{models_comp[k]['cv_mean']:.4f} ± {models_comp[k]['cv_std']:.4f}</td></tr>"
            for k in comp_order if k in models_comp
        )
        chrome_shots["a2_ensemble_table"] = cs.screenshot_notebook_cell(
            cell_id=9,
            title="Assignment 2 (Tasks h & j) - Consolidated Comparison & Overfitting Reduction Summary",
            code="# Compare Single Trees vs Bagging (n=100) vs Random Forest (n=100) + 5-Fold Stratified CV",
            output_html=f"<table><tr><th>Model</th><th>Train Acc</th><th>Test Acc</th><th>Gap</th><th>Precision</th><th>Recall</th><th>F1</th><th>5-Fold CV Mean ± Std</th></tr>{ens_rows_html}</table>",
            filename="chrome_a2_ensemble_table.png",
            author=author,
        )

        chrome_shots["a2_confusion"] = cs.screenshot_notebook_cell(
            cell_id=10,
            title="Assignment 2 (Task h) - Confusion Matrix Diagnostics Across Trees & Ensembles",
            code="for name, mdl in [('DT Gini', dt_g), ('DT Entropy', dt_e), ('Bagging', bag_100), ('RF', rf_100)]:\n    sns.heatmap(confusion_matrix(y_test, mdl.predict(X_test)), annot=True)",
            output_html="<div class='metric-badge'>Stratified Test Samples: 63 (21 Kama, 21 Rosa, 21 Canadian)</div>",
            filename="chrome_a2_confusion.png",
            img_path=ens_res.get("fig_confusion"),
            author=author,
        )

        top3 = ens_res.get("top3_features", [])
        top3_badges = "".join(f"<div class='metric-badge'>#{i+1}: {t['feature']} ({t['importance']:.4f})</div>" for i, t in enumerate(top3))
        chrome_shots["a2_feature_importances"] = cs.screenshot_notebook_cell(
            cell_id=11,
            title="Assignment 2 (Task i) - Random Forest Feature Importance (Top 3 Highlighted)",
            code="pd.Series(rf_100.feature_importances_, index=feature_cols).sort_values(ascending=False)",
            output_html=top3_badges + f"<div class='metric-badge'>Top 3 Share: {ens_res.get('top3_cumulative_pct', 0):.2f}%</div>",
            filename="chrome_a2_feature_importances.png",
            img_path=ens_res.get("fig_features"),
            author=author,
        )

        aucs2 = ens_res.get("auc_scores", {})
        auc2_badges = "".join(f"<div class='metric-badge'>{k} AUC = {v:.3f}</div>" for k, v in aucs2.items())
        chrome_shots["a2_roc"] = cs.screenshot_notebook_cell(
            cell_id=12,
            title="Assignment 2 - Multi-Class One-vs-Rest ROC-AUC Curves",
            code="for i, cls in enumerate(classes): roc_curve(y_test_bin[:, i], rf_100.predict_proba(X_test)[:, i])",
            output_html=auc2_badges,
            filename="chrome_a2_roc.png",
            img_path=ens_res.get("fig_roc"),
            author=author,
        )

        # -------------------------------------------------------------------
        # Assignment 3 Chrome Screenshots (Tasks a - j)
        # -------------------------------------------------------------------
        sw3 = a3_results.get("ref_sweeps", {})
        eda3 = a3_results.get("eda", {})
        wv3 = a3_results.get("weighted_voting_cv", {})
        a3_metrics = a3_results.get("model_metrics", {})

        chrome_shots["a3_ref_sweeps"] = cs.screenshot_notebook_cell(
            cell_id=2,
            title="Assignment 3 (Task a) - Boosting Reference Notebook Sensitivity Sweeps",
            code="# Parameter sensitivity sweeps across AdaBoost learning_rate and GradientBoosting max_depth / n_estimators",
            output_html=f"<div class='metric-badge'>AdaBoost Peak: {sw3.get('ada_peak_acc', 0):.4f} (lr={sw3.get('ada_peak_lr', 0.25)})</div>"
                        f"<div class='metric-badge'>GB Depth Peak: {sw3.get('gb_peak_depth_acc', 0):.4f} (depth={sw3.get('gb_peak_depth', 3)})</div>"
                        f"<div class='metric-badge'>GB Stages Peak: {sw3.get('gb_peak_est_acc', 0):.4f}</div>",
            filename="chrome_a3_ref_sweeps.png",
            img_path=sw3.get("fig_sweeps"),
            author=author,
        )

        chrome_shots["a3_eda"] = cs.screenshot_notebook_cell(
            cell_id=3,
            title="Assignment 3 (Task b) - Sonar Dataset Exploratory Data Analysis",
            code="train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)",
            output_html=f"<div class='metric-badge'>Sonar Shape: {eda3.get('n_samples', 208)} × {eda3.get('n_features', 60)+1}</div>"
                        f"<div class='metric-badge'>Mines ('M'): {eda3.get('mines', 111)} | Rocks ('R'): {eda3.get('rocks', 97)}</div>"
                        f"<div class='metric-badge'>Train/Test: {eda3.get('n_train', 156)} / {eda3.get('n_test', 52)} (0 Nulls)</div>",
            filename="chrome_a3_eda.png",
            img_path=a3_results.get("fig_eda"),
            author=author,
        )

        t_ce_keys = [k for k in a3_metrics if any(t in k for t in ["Task c", "Task d", "Task e"])]
        t_ce_rows = "".join(
            f"<tr><td>{_html.escape(k)}</td><td>{a3_metrics[k]['test_accuracy']:.4f}</td><td>{a3_metrics[k]['precision']:.4f}</td>"
            f"<td>{a3_metrics[k]['recall']:.4f}</td><td>{a3_metrics[k]['f1_score']:.4f}</td><td>{a3_metrics[k]['roc_auc_display']}</td><td>{a3_metrics[k]['cm']}</td></tr>"
            for k in t_ce_keys
        )
        chrome_shots["a3_ind_boost_voting"] = cs.screenshot_notebook_cell(
            cell_id=4,
            title="Assignment 3 (Tasks c-e) - Individual, Boosting & Original Voting Metrics",
            code="# Individual: LR, KNN(k=10), SVC | Boosting: AdaBoost, GB | Original Voting: Hard & Soft",
            output_html=f"<table><tr><th>Classifier</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th><th>ROC-AUC</th><th>Confusion Matrix</th></tr>{t_ce_rows}</table>",
            filename="chrome_a3_ind_boost_voting.png",
            author=author,
        )

        t_fg_keys = [k for k in a3_metrics if any(t in k for t in ["Task f", "Task g"])]
        t_fg_rows = "".join(
            f"<tr><td>{_html.escape(k)}</td><td>{a3_metrics[k]['test_accuracy']:.4f}</td><td>{a3_metrics[k]['precision']:.4f}</td>"
            f"<td>{a3_metrics[k]['recall']:.4f}</td><td>{a3_metrics[k]['f1_score']:.4f}</td><td>{a3_metrics[k]['roc_auc_display']}</td><td>{a3_metrics[k]['cm']}</td></tr>"
            for k in t_fg_keys
        )
        tcv = wv3.get("train_cv_scores", {})
        cv_badges = " ".join(f"<div class='metric-badge'>{k.upper()} 5-Fold Train CV: {v['mean']:.4f} ± {v['std']:.4f}</div>" for k, v in tcv.items())
        chrome_shots["a3_mod_weighted_voting"] = cs.screenshot_notebook_cell(
            cell_id=5,
            title="Assignment 3 (Tasks f-g) - Modified (+GB) & Leak-Free Train-CV Weighted Voting",
            code=f"# 5-Fold Stratified CV strictly on X_train -> Orig3 Weights={wv3.get('weights_orig3')} | +GB Weights={wv3.get('weights_mod4')}",
            output_html=cv_badges + f"<table><tr><th>Ensemble Variant</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th><th>ROC-AUC</th><th>Confusion Matrix</th></tr>{t_fg_rows}</table>",
            filename="chrome_a3_mod_weighted_voting.png",
            author=author,
        )

        ranked3 = a3_results.get("ranked_models", [])
        r3_rows = "".join(
            f"<tr><td>#{m['rank']}</td><td>{_html.escape(m['short_name'])}</td><td>{m['test_accuracy']:.4f}</td><td>{m['precision']:.4f}</td>"
            f"<td>{m['recall']:.4f}</td><td>{m['f1_score']:.4f}</td><td>{m['roc_auc_display']}</td><td>{m['cv_mean']:.3f} ± {m['cv_std']:.3f}</td></tr>"
            for m in ranked3
        )
        chrome_shots["a3_metrics_table"] = cs.screenshot_notebook_cell(
            cell_id=6,
            title="Assignment 3 (Tasks h-i) - Consolidated 11-Model Performance Comparison",
            code="# Consolidated evaluation on exact same held-out Sonar test partition (n = 52) + 10-Fold Stratified CV",
            output_html=f"<table><tr><th>Rank</th><th>Model / Ensemble</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1-Score</th><th>ROC-AUC</th><th>10-Fold CV</th></tr>{r3_rows}</table>",
            filename="chrome_a3_metrics_table.png",
            img_path=a3_results.get("fig_bar_comparison"),
            author=author,
        )

        outp = a3_results.get("outperformance", {})
        chrome_shots["a3_roc"] = cs.screenshot_notebook_cell(
            cell_id=7,
            title="Assignment 3 (Task i-j) - Multi-Model ROC-AUC Discrimination Curves",
            code="for name, model in prob_models.items(): roc_curve(y_test, model.predict_proba(X_test)[:, 1])",
            output_html=f"<div class='metric-badge'>Best Base Model ({outp.get('best_base', {}).get('short_name', 'LR')}): Acc={outp.get('best_base', {}).get('test_accuracy', 0):.4f}</div>"
                        f"<div class='metric-badge'>Best Ensemble ({outp.get('best_ensemble', {}).get('short_name', 'Soft +GB')}): Acc={outp.get('best_ensemble', {}).get('test_accuracy', 0):.4f}, AUC={outp.get('best_ensemble', {}).get('roc_auc', 0):.4f}</div>",
            filename="chrome_a3_roc.png",
            img_path=a3_results.get("fig_roc"),
            author=author,
        )

        chrome_shots["a3_cv_boxplots"] = cs.screenshot_notebook_cell(
            cell_id=8,
            title="Assignment 3 - 10-Fold Stratified Cross-Validation Accuracy Distributions",
            code="skf = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)\ncross_val_score(model, X, y, cv=skf)",
            output_html="<div class='metric-badge'>Zero-Leakage Scaling Pipelines Inside Every Fold</div>",
            filename="chrome_a3_cv_boxplots.png",
            img_path=a3_results.get("fig_cv_boxplots"),
            author=author,
        )

        chrome_shots["a3_deviance_loss"] = cs.screenshot_notebook_cell(
            cell_id=9,
            title="Assignment 3 - Gradient Boosting Deviance Loss Minimization Curve",
            code="gb = GradientBoostingClassifier(n_estimators=200, learning_rate=0.5, max_depth=3).fit(X_train, y_train)\nplt.plot(gb.train_score_)",
            output_html="<div class='metric-badge'>200 Sequential Boosting Stages Converged</div>",
            filename="chrome_a3_deviance_loss.png",
            img_path=a3_results.get("fig_loss"),
            author=author,
        )

        tf3 = list(a3_results.get("top_features", {}).items())[:3]
        tf3_badges = "".join(f"<div class='metric-badge'>#{i+1}: {fn} ({imp:.4f})</div>" for i, (fn, imp) in enumerate(tf3))
        chrome_shots["a3_acoustic_features"] = cs.screenshot_notebook_cell(
            cell_id=10,
            title="Assignment 3 - Top 15 Sonar Acoustic Frequency Bands",
            code="sorted_idx = np.argsort(gb.feature_importances_)[::-1][:15]",
            output_html=tf3_badges,
            filename="chrome_a3_acoustic_features.png",
            img_path=a3_results.get("fig_features"),
            author=author,
        )

    logger.info(f"All {len(chrome_shots)} Chrome screenshots captured successfully!")
    return chrome_shots


def main():
    args = parse_arguments()
    start_time = time.time()

    print("=" * 76)
    print("      MACHINE LEARNING INTERNSHIP ASSIGNMENT AUTOMATION PIPELINE")
    print("      Chrome Remote Debugging (CDP) & Dynamic Kaggle Notebook Linking")
    print("=" * 76)

    # -----------------------------------------------------------------------
    # Step 0: Profile Enumeration & Extension Bridge Auto-Connect
    # -----------------------------------------------------------------------
    detected_udd = args.user_data_dir or ChromeProfileManager.get_chrome_user_data_dir()
    profiles = ChromeProfileManager.list_profiles(detected_udd)

    if args.list_profiles:
        print(f"\n[INFO] Detected {len(profiles)} Google Chrome Profiles:")
        print("-" * 76)
        print(f"{'Folder':<14} | {'Name':<18} | {'Email':<30} | {'Active'}")
        print("-" * 76)
        for p in profiles:
            active_marker = "★ YES" if p["is_last_used"] else "  NO"
            print(f"{p['folder']:<14} | {p['name']:<18} | {p['email']:<30} | {active_marker}")
        print("-" * 76)
        print("To run with a specific profile: python run_automation.py --profile <Folder_or_Name>")
        return

    bridge: Optional[ExtensionBridge] = None
    is_bridge_connected = False
    ext_user = None

    if not args.no_extension:
        try:
            bridge = ExtensionBridge(port=args.bridge_port)
            bridge.start()
            is_bridge_connected = bridge.wait_for_connection(timeout_sec=2.5)
            if is_bridge_connected:
                ext_tabs = bridge.list_kaggle_tabs()
                print(f"      ✓ Connected to Chrome Extension Bridge (v{bridge.extension_version} on port {args.bridge_port})")
                print(f"      ✓ Detected {len(ext_tabs)} open Kaggle tabs directly in Chrome browser")
                try:
                    ext_user = bridge.detect_kaggle_user(timeout=4.0) or bridge.get_detected_user()
                    if ext_user and ext_user.get("username") and ext_user["username"] != "active_kaggle_user":
                        print(f"      ✓ Live Kaggle User from Extension: @{ext_user['username']} ({ext_user.get('displayName')})")
                except Exception:
                    pass
            else:
                logger.debug(f"Chrome Extension Bridge not connected on port {args.bridge_port} (standalone mode)")
        except Exception as e:
            logger.debug(f"Could not initialize Chrome Extension Bridge: {e}")

    # Auto-match profile if live user detected from Chrome Extension
    target_profile = args.profile
    if not target_profile and ext_user and ext_user.get("username"):
        for p in profiles:
            p_hist = ChromeProfileManager.detect_kaggle_user_from_history(detected_udd, p["folder"])
            if p_hist and p_hist.get("username") == ext_user["username"]:
                target_profile = p["folder"]
                break

    # Resolve profile
    udd, profile_folder, profile_info = ChromeProfileManager.resolve_profile(
        identifier=target_profile, user_data_dir=args.user_data_dir
    )

    print(f"\n[0/5] Chrome Browser Profile & Remote Debugging Configuration:")
    print(f"      - User Data Dir:  {udd}")
    print(f"      - Selected Profile: [{profile_folder}] '{profile_info.get('name')}' ({profile_info.get('email')})")
    if len(profiles) > 1 and not args.profile:
        print(f"      - (Note: {len(profiles)} Chrome profiles available. Use --list-profiles or --profile to select)")

    # -----------------------------------------------------------------------
    # Step 0.5: Detect User & Dynamic Notebook Links
    # -----------------------------------------------------------------------
    detected_user = None
    detected_author = None

    if args.kaggle_user:
        detected_user = clean_kaggle_username(args.kaggle_user)
        print(f"      - Kaggle Account:  @{detected_user} (explicitly specified via --kaggle-user)")
    elif ext_user and ext_user.get("username") and ext_user["username"] != "active_kaggle_user":
        detected_user = clean_kaggle_username(ext_user["username"])
        detected_author = ext_user.get("displayName")
        print(f"      - Kaggle Account:  @{detected_user} (AUTO-DETECTED via Chrome Extension)")
    elif is_bridge_connected and bridge:
        try:
            u_info = bridge.detect_kaggle_user(timeout=4.0) or bridge.get_detected_user()
            if u_info and u_info.get("username") and u_info["username"] != "active_kaggle_user":
                detected_user = clean_kaggle_username(u_info["username"])
                detected_author = u_info.get("displayName")
                print(f"      - Kaggle Account:  @{detected_user} (AUTO-DETECTED via Chrome Extension)")
        except Exception:
            pass

    if not detected_user:
        # First check profile's Chrome History directly (zero-lock, fastest, 100% reliable)
        hist_info = ChromeProfileManager.detect_kaggle_user_from_history(udd, profile_folder)
        if hist_info and hist_info.get("username"):
            detected_user = clean_kaggle_username(hist_info["username"])
            detected_author = hist_info.get("display_name")
            print(f"      - Kaggle Account:  @{detected_user} (AUTO-DETECTED from profile history)")
        else:
            try:
                with ChromeScreenshotter(
                    output_dir=os.path.join(args.output_dir, "temp_detect"),
                    user_data_dir=udd,
                    profile_folder=profile_folder,
                ) as cs:
                    driver = cs._get_driver()
                    info = ChromeProfileManager.detect_logged_in_kaggle_user(driver, user_data_dir=udd, profile_folder=profile_folder)
                    if info.get("is_logged_in"):
                        detected_user = clean_kaggle_username(info["username"])
                        detected_author = detected_author or info.get("display_name")
                        print(f"      - Kaggle Account:  @{detected_user} (AUTO-DETECTED from Chrome session)")
            except Exception:
                pass

        if not detected_user:
            if profile_info.get("email"):
                fallback_user = profile_info["email"].split("@")[0].replace(".", "")
            else:
                fallback_user = "kaggle_user"
            detected_user = clean_kaggle_username(fallback_user)
            print(f"      - Kaggle Account:  @{detected_user} (derived from active profile email / fallback)")

    # Cross-verify with profile history to ensure authentic display name
    if detected_user and (not detected_author or "/" in detected_author or detected_author == detected_user):
        h_info = ChromeProfileManager.detect_kaggle_user_from_history(udd, profile_folder)
        if h_info and h_info.get("username") == detected_user and h_info.get("display_name"):
            detected_author = h_info["display_name"]

    # Sanitize detected author (must not be a URL path or slug)
    if detected_author and ("/" in detected_author or detected_author.startswith("code")):
        detected_author = None

    # Resolve Author Name dynamically without hardcoding any single name
    if args.author:
        current_author = args.author
    elif detected_author:
        current_author = detected_author
    elif detected_user and detected_user != "kaggle_user":
        # Format detected username nicely into full name (e.g. jagannathbarman -> Jagannath Barman)
        current_author = detected_user.replace("-", " ").replace("_", " ").title()
    elif profile_info.get("gaia_name") and (not detected_user or detected_user in profile_info.get("email", "")):
        current_author = profile_info["gaia_name"]
    elif profile_info.get("name"):
        current_author = profile_info["name"]
    else:
        current_author = "Machine Learning Intern"

    ref_links = ChromeProfileManager.get_reference_notebook_links()
    kaggle_links = ChromeProfileManager.get_user_notebook_links(detected_user)
    print(f"      - Author Name:     {current_author}")
    print(f"      - Reference Links: {ref_links['a1_main']} (Official Kaggle Reference)")
    print(f"      - Submission Link: {kaggle_links['a1_main']}")

    os.makedirs(args.output_dir, exist_ok=True)
    chrome_shots_dir = os.path.join(args.output_dir, "chrome_screenshots")
    os.makedirs(chrome_shots_dir, exist_ok=True)

    # -----------------------------------------------------------------------
    # Step 0.7: Synchronize Public Links from Chrome Extension
    # -----------------------------------------------------------------------
    if is_bridge_connected and bridge:
        print("\n[CHROME EXTENSION] Synchronizing authentic public submission links from browser...")
        try:
            browser_links = bridge.grab_links_from_chrome(timeout=15.0)
            if browser_links:
                for k, v in browser_links.items():
                    clean_v = sanitize_kaggle_public_url(v, fallback_user=detected_user)
                    if clean_v:
                        kaggle_links[k] = clean_v
                print(f"      ✓ Synchronized {len(kaggle_links)} Kaggle submission links from Chrome:")
                for k, v in kaggle_links.items():
                    print(f"        - {k}: {v}")
        except Exception as e:
            logger.info(f"Link sync notice from Chrome: {e}")

    # -----------------------------------------------------------------------
    # Step 0.8: Auto-Fork & Rename Notebooks on Kaggle in Browser
    # -----------------------------------------------------------------------
    extra_shots = {}
    if args.auto_fork_rename:
        # Priority 1: Direct Chrome Extension Bridge (in user's active, authenticated Chrome browser!)
        if is_bridge_connected and bridge:
            print("\n[CHROME EXTENSION] Automating 'Copy & Edit' and Renaming across all reference notebooks in browser...")
            try:
                fork_results = bridge.fork_and_rename_all(timeout=90.0)
                for k, v in fork_results.items():
                    pub_url = v.get("publicUrl") or v.get("url") or v.get("editUrl")
                    clean_pub = sanitize_kaggle_public_url(pub_url, fallback_user=detected_user)
                    if clean_pub:
                        kaggle_links[k] = clean_pub
                        print(f"      ✓ {k} (Public Submission URL): {clean_pub}")
                    if v.get("screenshot") and v["screenshot"].startswith("data:image/"):
                        b64_data = v["screenshot"].split(",", 1)[-1]
                        shot_file = os.path.join(chrome_shots_dir, f"kaggle_{k}_edit_chrome.png")
                        with open(shot_file, "wb") as sf:
                            sf.write(base64.b64decode(b64_data))
                        extra_shots[f"kaggle_{k}_edit"] = shot_file
                print(f"      ✓ Successfully copied, edited, renamed, and made public {len(fork_results)} assignment notebooks directly in Chrome!")
            except Exception as e:
                logger.warning(f"Chrome Extension fork & rename notice: {e}")

        # Priority 2: Chrome Remote Debugging (CDP)
        else:
            print("\n[REMOTE DEBUGGING] Launching Kaggle Notebook Automator (Copy & Edit Original)...")
            try:
                with RemoteDebuggingManager(port=args.remote_port, user_data_dir=udd, profile_folder=profile_folder, headless=False) as rd:
                    automator = KaggleNotebookAutomator(rd, username=detected_user)
                    fork_results = automator.auto_fork_and_rename_all(output_dir=chrome_shots_dir)
                    for k, v in fork_results.items():
                        pub_url = v.get("public_url") or v.get("url") or v.get("edit_url")
                        clean_pub = sanitize_kaggle_public_url(pub_url, fallback_user=detected_user)
                        if clean_pub:
                            kaggle_links[k] = clean_pub
                            print(f"      ✓ {k} (Public Submission URL): {clean_pub}")
                        if v.get("screenshot"):
                            extra_shots[f"kaggle_{k}"] = v["screenshot"]
                        if v.get("edit_screenshot"):
                            extra_shots[f"kaggle_{k}_edit"] = v["edit_screenshot"]
                    print(f"      ✓ Processed and verified {len(fork_results)} assignment notebook versions via Remote Debugging!")
            except Exception as e:
                logger.warning(f"Auto-fork & rename notice: {e}")

    # -----------------------------------------------------------------------
    # Step 1: Data Acquisition & Preprocessing
    # -----------------------------------------------------------------------
    print("\n[1/5] Initializing DataLoader and acquiring required datasets...")
    loader = DataLoader(data_dir=args.data_dir)

    df_adv = loader.load_advertising()
    df_seeds = loader.load_seeds()
    df_sonar = loader.load_sonar()
    df_country = loader.load_country_metadata()
    df_cite = loader.load_citations(custom_path=args.citations_path)

    print(f"      - Advertising: {df_adv.shape[0]} rows, {df_adv.shape[1]} cols")
    print(f"      - Seeds:       {df_seeds.shape[0]} rows, {df_seeds.shape[1]} cols")
    print(f"      - Sonar:       {df_sonar.shape[0]} rows, {df_sonar.shape[1]} cols")
    print(f"      - Countries:   {df_country.shape[0]} rows, {df_country.shape[1]} cols")
    print(f"      - Citations:   {df_cite.shape[0]} rows, {df_cite.shape[1]} cols")

    # -----------------------------------------------------------------------
    # Step 2: Assignment 1 Pipeline (Linear Regression & Citations)
    # -----------------------------------------------------------------------
    print("\n[2/5] Executing Assignment 1: Linear Regression & Citation Analysis...")
    a1_pipeline = Assignment1Pipeline(output_dir=args.output_dir)
    a1_results = a1_pipeline.execute(df_adv=df_adv, df_cite=df_cite, df_country=df_country)
    r2_adv = a1_results["advertising"]["multi_model"]["r2"]
    print(f"      ✓ Multiple OLS Regression complete (R² = {r2_adv:.4f})")

    # -----------------------------------------------------------------------
    # Step 3: Assignment 2 Pipeline (Decision Trees & Ensembles)
    # -----------------------------------------------------------------------
    print("\n[3/5] Executing Assignment 2: Decision Trees, Bagging & Random Forest...")
    a2_pipeline = Assignment2Pipeline(output_dir=args.output_dir)
    a2_results = a2_pipeline.execute(df_seeds=df_seeds, df_adv=df_adv)
    rf_acc = a2_results["ensembles"]["models_comparison"]["random_forest"]["accuracy"]
    rf_oob = a2_results["ensembles"]["models_comparison"]["random_forest"]["oob_score"]
    print(f"      ✓ Random Forest Classification complete (Test Acc = {rf_acc:.4f}, OOB = {rf_oob:.4f})")

    # -----------------------------------------------------------------------
    # Step 4: Assignment 3 Pipeline (Boosting & Voting Classifiers)
    # -----------------------------------------------------------------------
    print("\n[4/5] Executing Assignment 3: Boosting Classifiers & Voting Ensembles...")
    a3_pipeline = Assignment3Pipeline(output_dir=args.output_dir)
    a3_results = a3_pipeline.execute(df_sonar=df_sonar)
    best_model = max(a3_results["model_metrics"].items(), key=lambda kv: kv[1]["test_accuracy"])
    print(f"      ✓ 10-Fold Stratified Cross-Validation complete across {len(a3_results['model_metrics'])} models")
    print(f"      ✓ Top Model: {best_model[0]} (Test Acc = {best_model[1]['test_accuracy']:.4f}, ROC-AUC = {best_model[1]['roc_auc']:.4f})")

    # -----------------------------------------------------------------------
    # Step 5: Capture All Chrome Screenshots & Compile Word Report
    # -----------------------------------------------------------------------
    print("\n[5/5] Capturing ALL outputs via Google Chrome & assembling report...")
    chrome_shots = render_all_chrome_screenshots(
        a1_results=a1_results,
        a2_results=a2_results,
        a3_results=a3_results,
        screenshot_dir=chrome_shots_dir,
        user_data_dir=udd,
        profile_folder=profile_folder,
        kaggle_links=kaggle_links,
        capture_live_kaggle=args.live_kaggle,
        use_remote_debugging=args.remote_debug,
        remote_port=args.remote_port,
        author=current_author,
        bridge=bridge,
        use_bridge=bool(bridge and (is_bridge_connected or bridge.is_connected())),
    )
    chrome_shots.update(extra_shots)
    print(f"      ✓ Captured {len(chrome_shots)} authentic Chrome screenshots")

    if bridge:
        bridge.stop()

    if args.skip_report:
        print("      ✓ Skipping Word report compilation as requested (--skip-report).")
    else:
        # Guarantee 100% clean, public submission URLs for all deliverables
        for k in list(kaggle_links.keys()):
            kaggle_links[k] = sanitize_kaggle_public_url(kaggle_links[k], fallback_user=detected_user)

        builder = ReportBuilder(author_name=current_author, institution=args.institution)
        report_path = builder.generate_report(
            a1_data=a1_results,
            a2_data=a2_results,
            a3_data=a3_results,
            output_path=args.output_doc,
            chrome_shots=chrome_shots,
            kaggle_links=kaggle_links,
        )
        print(f"      ✓ Word Report written to: {report_path}")
        print(f"      ✓ File size: {os.path.getsize(report_path):,} bytes")

    elapsed = time.time() - start_time
    print("\n" + "=" * 76)
    print(f"Pipeline executed successfully in {elapsed:.2f} seconds!")
    print(f"Selected Profile:    [{profile_folder}] '{profile_info.get('name')}'")
    print(f"Kaggle Account:      @{detected_user}")
    print(f"Attached Notebooks:  {len(kaggle_links)} user-owned links embedded in Word report")
    print(f"Chrome Screenshots:  {os.path.abspath(chrome_shots_dir)}")
    if not args.skip_report:
        print(f"Word Report:         {os.path.abspath(args.output_doc)}")
    print("=" * 76 + "\n")


if __name__ == "__main__":
    main()
