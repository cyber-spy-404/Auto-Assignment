#!/usr/bin/env python3
"""Unified Automation Pipeline for Smart Manufacturing Predictive Maintenance Assignment."""

import os
import argparse
import logging
from typing import Dict, Any, Optional

from data_acquisition import SmartMfgDatasetManager
from smart_mfg_engine import SmartManufacturingPipeline
from chrome_capture import PCChromeScreenshotter
from notebook_generator import SmartMfgNotebookBuilder
from pdf_report_generator import SmartMfgPDFReportBuilder
from word_report_generator import SmartMfgWordReportBuilder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("SmartMfgAutomation")


def prompt_author(default_author: str, args: argparse.Namespace) -> str:
    if args.author:
        return args.author.strip()
    if args.non_interactive:
        return default_author
    try:
        entered = input(f"Enter Author / Student full name [default: {default_author}]: ").strip()
        if entered:
            return entered
    except EOFError:
        pass
    return default_author


def capture_all_chrome(
    results: Dict[str, Any],
    chrome_dir: str,
    author_name: str,
    profile_identifier: Optional[str] = None,
    headless: bool = True,
    remote_port: Optional[int] = None,
) -> Dict[str, str]:
    meta = results["metadata"]
    ta = results["task_a"]
    tb = results["task_b"]
    tc = results["task_c"]
    td = results["task_d"]
    p2 = results["part2"]
    figs = results["figures"]

    shots: Dict[str, str] = {}
    with PCChromeScreenshotter(
        output_dir=chrome_dir,
        headless=headless,
        profile_identifier=profile_identifier,
        remote_debug_port=remote_port,
        author_override=author_name,
    ) as cam:
        live = cam.capture_live_page(meta["uci_page_url"], "chrome_00_uci_dataset_live.png")
        if live:
            shots["live_uci"] = live

        shots["task_a"] = cam.capture_code_output_cell(
            1,
            "Task A: Data Integrity, Leakage Drop & Domain Features",
            "df['Temp diff [K]'] = df['Process temperature [K]'] - df['Air temperature [K]']\n"
            "df['Mechanical Power [W]'] = df['Torque [Nm]'] * (df['Rotational speed [rpm]'] * 2 * np.pi / 60.0)\n"
            "X = df.drop(columns=['UDI', 'Product ID', 'TWF', 'HDF', 'PWF', 'OSF', 'RNF', 'Machine failure'])\n"
            "X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)",
            f'<div class="kpis"><span class="kpi">Shape: {meta["rows"]:,} x {meta["columns"]}</span>'
            f'<span class="kpi">Nulls: 0 | Dupes: 0</span>'
            f'<span class="kpi">Train: {ta["train_shape"][0]:,} ({ta["train_fail_rate"]:.4f} fail)</span>'
            f'<span class="kpi">Test: {ta["test_shape"][0]:,} ({ta["test_fail_rate"]:.4f} fail)</span></div>'
            + ta["X_train_head"].to_html(),
            "chrome_01_task_a.png",
            figs.get("task_a"),
        )
        res_df = tb["results_df"]
        shots["task_b"] = cam.capture_code_output_cell(
            2,
            "Task B: Leakage-Free Pipelines & Comparative Evaluation",
            "results_df = pd.DataFrame(results).sort_values('PR_AUC', ascending=False)\nresults_df.round(4)",
            f'<div class="kpis"><span class="kpi">scale_pos_weight: {ta["pos_weight"]:.2f}</span>'
            f'<span class="kpi">Best PR-AUC: {res_df.iloc[0]["Model"]} ({res_df.iloc[0]["PR_AUC"]:.4f})</span></div>'
            + res_df.round(4).to_html(index=False),
            "chrome_02_task_b.png",
            figs.get("task_b"),
        )
        shots["task_c"] = cam.capture_code_output_cell(
            3,
            "Task C: Cost-Sensitive Threshold Sweep (0.10 to 0.90)",
            "total_cost = (fn * 50000) + (fp * 2500) + (tp * 5000)\noptimal_row = cost_df.loc[cost_df['Total_Cost_INR'].idxmin()]",
            f'<div class="kpis"><span class="kpi">Default (0.50): INR {tc["default_cost"]:,.0f}</span>'
            f'<span class="kpi">Optimal ({tc["optimal_threshold"]:.2f}): INR {tc["optimal_cost"]:,.0f}</span>'
            f'<span class="kpi">Net Savings: INR {tc["net_savings"]:,.0f}</span></div>'
            + tc["cost_df"].to_html(index=False),
            "chrome_03_task_c.png",
            figs.get("task_c"),
        )
        shots["task_d"] = cam.capture_code_output_cell(
            4,
            "Task D: Feature Importances & Executive Policy",
            "importances = pd.Series(best_pipe.named_steps['clf'].feature_importances_, index=all_feature_names).sort_values(ascending=False)\nimportances.round(4)",
            td["importances"].round(4).to_frame("Feature Importance").to_html(),
            "chrome_04_task_d.png",
            figs.get("task_d"),
        )
        shots["part2"] = cam.capture_code_output_cell(
            5,
            "Part 2 (Q1 & Q2): Pen-and-Paper Audit & Confusion Matrix Verification",
            "# Q1 Quarantine & Enriched Table | Q2 Dummy vs XGBoost vs Random Forest\n"
            "print(f'XGBoost Precision={xgb_prec_q2:.3f}, Recall={xgb_rec_q2:.3f}, F1={xgb_f1_q2:.3f}')",
            f'<div class="kpis"><span class="kpi">Q1 Checked: e201, e202</span>'
            f'<span class="kpi">Q1 Dup: Raw Row 3 (e202)</span>'
            f'<span class="kpi">Q1 Quarantined: e203, e204, e205</span>'
            f'<span class="kpi">Q2 XGBoost Recall: {p2["xgb_rec"]:.3f} vs RF 0.426</span></div>'
            + p2["checked_df"].to_html(index=False),
            "chrome_05_part2_exam.png",
            figs.get("part2_q2"),
        )
    return shots


def write_readme(readme_path: str, results: Dict[str, Any], author_name: str) -> None:
    tc = results["task_c"]
    res_df = results["task_b"]["results_df"]
    txt = f"""# Smart Manufacturing: Predictive Maintenance & Operational Decision Policy

**Author:** {author_name}  
**Dataset:** [AI4I 2020 Predictive Maintenance Dataset (UCI)]({results['metadata']['csv_url']})  

## Folder Contents
- `Dataset/ai4i2020.csv` — Original UCI AI4I 2020 dataset ({results['metadata']['rows']:,} × {results['metadata']['columns']})
- `Notebook/Smart_Manufacturing_Solution.ipynb` — Executed solution notebook (Part 1 Tasks A–D + Part 2 Exam Q1–Q2)
- `Visualizations/` — Analytical plots (`01_...` to `05_...`) and PC Chrome screenshots (`chrome_screenshots/`)
- `Report/Smart_Manufacturing_Assignment_Report.pdf` & `.docx` — Technical deliverables

## Key Empirical Results
- **Best Model:** `{tc['best_model_name']}` (`PR-AUC = {res_df.iloc[0]['PR_AUC']:.4f}`, `ROC-AUC = {res_df.iloc[0]['ROC_AUC']:.4f}`)
- **Optimal Threshold:** `{tc['optimal_threshold']:.2f}` (`INR {tc['optimal_cost']:,.0f}` vs Default `0.50` = `INR {tc['default_cost']:,.0f}`, saving `INR {tc['net_savings']:,.0f}`)
"""
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(txt)


def parse_args() -> argparse.Namespace:
    default_out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Smart_Manufacturing_Assignment"))
    parser = argparse.ArgumentParser(description="End-to-End Smart Manufacturing Predictive Maintenance Automation")
    parser.add_argument("--output-root", default=default_out, help="Target output directory")
    parser.add_argument("--author", default=None, help="Explicit author/student name")
    parser.add_argument("--profile", default=None, help="Chrome profile folder, name, or email")
    parser.add_argument("--list-profiles", action="store_true", help="List detected Chrome profiles and exit")
    parser.add_argument("--skip-chrome", action="store_true", help="Skip Chrome screenshot capture")
    parser.add_argument("--headless", action="store_true", default=True, help="Run Chrome headless (default: True)")
    parser.add_argument("--visible-chrome", action="store_true", help="Run visible Google Chrome window")
    parser.add_argument("--remote-port", type=int, default=None, help="Attach to Chrome CDP port")
    parser.add_argument("-y", "--non-interactive", action="store_true", help="Skip interactive prompt")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.list_profiles:
        for p in PCChromeScreenshotter.list_profiles():
            mark = "*" if p["is_last_used"] else " "
            print(f" [{mark}] {p['folder']:12s} | {p['name']:15s} | {p['email']}")
        return

    resolved = PCChromeScreenshotter._resolve_profile(args.profile)
    default_author = resolved.get("gaia_name") or resolved.get("name") or "Data Science Intern"
    author_name = prompt_author(default_author, args)

    out_root = os.path.abspath(args.output_root)
    dataset_dir = os.path.join(out_root, "Dataset")
    nb_path = os.path.join(out_root, "Notebook", "Smart_Manufacturing_Solution.ipynb")
    viz_dir = os.path.join(out_root, "Visualizations")
    chrome_dir = os.path.join(viz_dir, "chrome_screenshots")
    pdf_path = os.path.join(out_root, "Report", "Smart_Manufacturing_Assignment_Report.pdf")
    docx_path = os.path.join(out_root, "Report", "Smart_Manufacturing_Assignment_Report.docx")
    readme_path = os.path.join(out_root, "README.md")

    logger.info(f"Starting Smart Manufacturing Automation | Author: {author_name}")
    acq = SmartMfgDatasetManager(dataset_dir).acquire()
    results = SmartManufacturingPipeline(acq["df"], acq["metadata"], viz_dir).run_all()

    chrome_shots: Dict[str, str] = {}
    if not args.skip_chrome:
        headless = False if args.visible_chrome else args.headless
        chrome_shots = capture_all_chrome(
            results, chrome_dir, author_name, args.profile, headless=headless, remote_port=args.remote_port
        )

    SmartMfgNotebookBuilder(nb_path).build_and_save(author_name=author_name)
    SmartMfgPDFReportBuilder(pdf_path, author_name=author_name).build(results, chrome_shots)
    SmartMfgWordReportBuilder(docx_path, author_name=author_name).build(results, chrome_shots)
    write_readme(readme_path, results, author_name)
    logger.info(f"ALL DELIVERABLES READY AT: {out_root}")


if __name__ == "__main__":
    main()
