# Data Engineering & EDA Assignment Automation Suite (`automation_eda`)

Modular, reproducible Python automation pipeline built strictly for **Assignment 01: End-to-End Data Acquisition, Data Cleaning, Exploratory Data Analysis and Machine Learning Readiness** (`Internship_Assignment_01_Data_Engineering_EDA.pdf`).

## Architecture

| Module | Responsibility |
| :--- | :--- |
| `data_acquisition.py` | Downloads and validates `Original_Dataset.csv` (Hotel Booking Demand, 119,390 × 32) with SHA-256 checksum & Kaggle provenance metadata without altering raw data. |
| `eda_engine.py` | Executes **Modules A–H (Q1–Q48)**: quality audit, cleaning & deduplication (`Cleaned_Dataset.csv`), IQR outlier Winsorization, 13 publication-grade visualizations, feature engineering/selection, and leakage-safe `Pipeline` baselines. |
| `notebook_generator.py` | Programmatically builds `Complete_EDA_and_Data_Engineering.ipynb` (nbformat 4.5) and executes every cell sequentially with inline plots and tables. |
| `pdf_report_generator.py` | Compiles `Report/Final_Technical_Report.pdf` using ReportLab with Q1–Q48 answers, empirical tables, and visualizations. |
| `run_assignment_automation.py` | Unified CLI orchestrator generating the exact Section 7 `Internship_Assignment_01/` folder structure. |

## Quick Start

```bash
pip install -r automation_eda/requirements.txt
python automation_eda/run_assignment_automation.py
```

### CLI Options
- `--output-root PATH` — Output directory for deliverables (default: `<repo>/Internship_Assignment_01`)
- `--author "Full Name"` — Set author display name without prompting
- `--kaggle-user HANDLE` — Set Kaggle username without prompting
- `-y`, `--non-interactive` — Skip interactive prompts and accept defaults
