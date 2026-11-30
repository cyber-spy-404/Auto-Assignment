# Data Engineering & EDA Assignment Automation Suite (`automation_eda`)

A modular, reproducible Python automation pipeline built specifically for **Assignment 01: End-to-End Data Acquisition, Data Cleaning, Exploratory Data Analysis and Machine Learning Readiness** (`Internship_Assignment_01_Data_Engineering_EDA.pdf`).

## Architecture

| Module | Responsibility |
| :--- | :--- |
| `data_acquisition.py` | Downloads and validates `Original_Dataset.csv` (Hotel Booking Demand, 119,390 × 32) with SHA-256 checksum & Kaggle provenance metadata without altering raw data. |
| `eda_engine.py` | Executes **Modules A–H (Q1–Q48)**: quality audit, cleaning & deduplication (`Cleaned_Dataset.csv`), IQR outlier Winsorization, 13 publication-grade plots, feature engineering/selection, and leakage-safe `Pipeline` baselines. |
| `chrome_capture.py` | Launches Google Chrome on your PC (auto-detecting profile & Kaggle session) to capture the live Kaggle dataset page and 2x Retina CDP screenshots of every module's code, tables, and plots. |
| `notebook_generator.py` | Programmatically generates `Complete_EDA_and_Data_Engineering.ipynb` (nbformat 4.5) and **executes every cell sequentially**, embedding stdout, HTML tables, and inline PNG charts. |
| `pdf_report_generator.py` | Compiles `Report/Final_Technical_Report.pdf` using ReportLab with Q1–Q48 answers, empirical tables, visualizations, and authentic PC Chrome screenshots. |
| `word_report_generator.py` | Compiles `Report/Final_Technical_Report.docx` using `python-docx` with styled tables, clickable hyperlinks, visualizations, and PC Chrome screenshots. |
| `run_assignment_automation.py` | Unified CLI orchestrator generating the complete `Internship_Assignment_01/` folder structure. |

## Quick Start

```bash
# 1. Install dependencies
pip install -r automation_eda/requirements.txt

# 2. List detected Chrome profiles on your PC
python automation_eda/run_assignment_automation.py --list-profiles

# 3. Run the complete end-to-end automation (builds Internship_Assignment_01/)
python automation_eda/run_assignment_automation.py --output-root ./Internship_Assignment_01
```

## CLI Options

- `--output-root PATH` — Output directory for deliverables (default: `../Internship_Assignment_01`)
- `--author "Full Name"` — Skip author prompt and set author display name explicitly
- `--profile NAME` — Choose Chrome profile (`Default`, `Profile 10`, email, or display name)
- `--kaggle-user HANDLE` — Skip Kaggle username prompt and set Kaggle handle explicitly
- `-y`, `--non-interactive` — Skip interactive prompts and use CLI / auto-detected defaults
- `--visible-chrome` — Run Google Chrome visibly instead of headless mode
- `--remote-port 9222` — Attach to an already-open Chrome Remote Debugging port
- `--skip-chrome` — Skip Chrome screenshot capture (offline/headless-no-browser mode)
