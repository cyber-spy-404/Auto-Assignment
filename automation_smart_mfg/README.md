# Smart Manufacturing Predictive Maintenance Automation (`automation_smart_mfg`)

Modular Python automation pipeline for **Data-Driven Manufacturing in Action** (`Smart_Manufacturing_Seminar_Coding_Challenge_and_Exam_Key (1).docx` & `Instructor_Evaluation_Guide.ipynb`).

## Architecture

| Module | Responsibility |
| :--- | :--- |
| `data_acquisition.py` | Downloads & validates UCI `ai4i2020.csv` (10,000 × 14, 0 nulls, 0 duplicates, SHA-256). |
| `smart_mfg_engine.py` | Runs Part 1 Tasks A–D (domain features, LogReg/RF/XGBoost pipelines, cost threshold sweep, feature importances) and Part 2 Q1–Q2 exam verification, generating 5 high-DPI figures. |
| `chrome_capture.py` | Captures live UCI dataset page and 2x-DPI PC Chrome screenshots of executed code & outputs. |
| `notebook_generator.py` | Generates and executes `Notebook/Smart_Manufacturing_Solution.ipynb` top-to-bottom. |
| `pdf_report_generator.py` | Compiles `Report/Smart_Manufacturing_Assignment_Report.pdf`. |
| `word_report_generator.py` | Compiles `Report/Smart_Manufacturing_Assignment_Report.docx`. |
| `run_smart_mfg_automation.py` | Unified CLI entrypoint with interactive author prompt & multi-profile Chrome support. |

## Quick Start

```bash
pip install -r automation_smart_mfg/requirements.txt
python automation_smart_mfg/run_smart_mfg_automation.py
```

### Non-Interactive / Custom Author
```bash
python automation_smart_mfg/run_smart_mfg_automation.py --author "Your Name" -y
```
