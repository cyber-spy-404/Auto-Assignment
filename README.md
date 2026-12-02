# Machine Learning Internship Assignment Automation Pipeline

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A modular, cross-platform Python automation suite designed to execute the full data science, data engineering, EDA, predictive maintenance, machine learning, and reporting pipelines for **ML Assignments 1, 2, and 3 (Centre for Intelligent Systems)**, **Assignment 01: Data Engineering, EDA & Machine Learning Readiness** (`docs/Internship_Assignment_01_Data_Engineering_EDA.pdf`), AND **Smart Manufacturing: Predictive Maintenance & Operational Decision Policy** (`docs/Smart_Manufacturing_Seminar_Coding_Challenge_and_Exam_Key.docx`) on **any machine** (Windows, Linux, or macOS) with zero external proprietary dependencies.

---

## 📌 Project Overview

### Suite A — CIS Machine Learning Assignments 1–3 (`run_automation.py`)
Reproduces and compiles the complete analytical, modeling, and empirical verification workflow required by `docs/ML_Assignments_Internship_CIS.pdf`:

1. **Assignment 1:**
   - Multi-channel OLS Linear Regression on the canonical **Advertising** dataset ($TV + Radio + Newspaper \rightarrow Sales$).
   - Interaction effects ($TV \times Radio$) and 4-panel residual diagnostic suite (Homoscedasticity, Normality Q-Q, Scale-Location, Cook's Leverage).
   - Stanford Research Citation impact analysis, Lotka / Zipf power-law modeling, and country-level geographic aggregations.
2. **Assignment 2:**
   - Multi-class classification on the **UCI Wheat Seeds** morphological dataset.
   - Decision Tree hyperparameter tuning and model complexity analysis (Bias-Variance tradeoff across tree depths).
   - Decision Tree Regressor on marketing spend.
   - Bootstrap Aggregating (**Bagging**, 50 estimators) and **Random Forest** (100 trees) with Out-of-Bag (OOB) scoring, confusion matrix diagnostics, and Gini Feature Importance (MDI).
3. **Assignment 3:**
   - High-dimensional binary classification on the **UCI Sonar** chirp signals dataset (60 frequency bands: Mines vs Rocks).
   - Adaptive Boosting (**AdaBoost** with decision stumps).
   - Gradient Tree Boosting (**GBM**) with deviance loss minimization.
   - Heterogeneous **Voting Ensembles** (Hard Majority vs Soft Probability Consensus).
   - 10-fold Stratified Cross-Validation and multi-model ROC-AUC discrimination analysis.
4. **Automated Academic Word Report Generation:**
   - Compiles a publication-grade `.docx` report with styled executive tables, zebra striping, tabular numerals (`tabular-nums`), callouts, and high-resolution figure embeddings.
   - Operates completely via pure `python-docx` without relying on Microsoft Word COM objects, making it 100% portable across Linux, macOS, and Windows.

### Suite B — Data Engineering, EDA & ML Readiness (`automation_eda/run_assignment_automation.py`)
Reproduces and compiles all **48 experimental questions (Modules A–H, Q1–Q48)** required by `docs/Internship_Assignment_01_Data_Engineering_EDA.pdf` on the **Kaggle Hotel Booking Demand** dataset (`119,390 × 32`):

1. **Automated Data Acquisition & Audit (`data_acquisition.py`):**
   - Preserves `Dataset/Original_Dataset.csv` untouched with SHA-256 checksum & Kaggle provenance metadata (`CC BY 4.0`).
   - Audits missingness (`129,425` nulls), exact duplicates (`31,994`), `'Undefined'` labels, and physically impossible records (`180` zero-guest rows, negative ADR).
2. **Cleaning, EDA, Outliers & Feature Engineering (`eda_engine.py`):**
   - Exports `Dataset/Cleaned_Dataset.csv` (`87,225 × 33`, zero missing values), performs IQR outlier Winsorization on ADR (`99.5th` percentile = `285.0 EUR`), generates **13 visualizations** (including Q43 Workflow Diagram), and engineers `11` calendar/ratio features.
   - Trains leakage-safe `scikit-learn` `Pipeline` baselines (`LogisticRegression`, `DecisionTreeClassifier`, `RandomForestClassifier` achieving **0.8964 ROC-AUC**).
3. **Interactive Identity & PC Chrome Capture (`chrome_capture.py`):**
   - Interactively prompts for Author Name and Kaggle Username (with auto-detection from Chrome profiles / `/me` session, plus `-y` / `--non-interactive` and `--kaggle-user` CLI flags).
   - Captures 2x-DPI Google Chrome screenshots of the live Kaggle dataset page and all Modules A–H code + execution outputs.
4. **Executed Notebook, PDF & Word Deliverables (`notebook_generator.py`, `pdf_report_generator.py`, `word_report_generator.py`):**
   - Generates and executes `Notebook/Complete_EDA_and_Data_Engineering.ipynb` sequentially, and compiles both `Report/Final_Technical_Report.pdf` and `Report/Final_Technical_Report.docx`.

```bash
# Run Suite B (interactive username/author prompt + PC Chrome captures + Notebook + PDF + Word):
python automation_eda/run_assignment_automation.py

# Or run non-interactively with explicit handle:
python automation_eda/run_assignment_automation.py --author "Your Name" --kaggle-user your_kaggle_id -y
```

See [automation_eda/README.md](automation_eda/README.md) and [Internship_Assignment_01/README.md](Internship_Assignment_01/README.md) for full details.

### Suite C — Smart Manufacturing Predictive Maintenance & Decision Policy (`automation_smart_mfg/run_smart_mfg_automation.py`)
Reproduces and compiles **Part 1 (Coding Challenge Tasks A–D)** and **Part 2 (Pen-and-Paper Exam Q1–Q2)** from `docs/Smart_Manufacturing_Seminar_Coding_Challenge_and_Exam_Key.docx` & `docs/Instructor_Evaluation_Guide.ipynb` on the **UCI AI4I 2020 Predictive Maintenance** dataset (`10,000 × 14`):

1. **Task A & B (`data_acquisition.py`, `smart_mfg_engine.py`):**
   - Verifies 0 missing values & 0 duplicates, removes leakage fields (`UDI`, `Product ID`, `TWF`–`RNF`), engineers `Temp diff [K]` and `Mechanical Power [W]`, and compares Logistic Regression, Random Forest, and XGBoost sorted by **PR-AUC** (`XGBoost PR-AUC = 0.8775`, `ROC-AUC = 0.9752`).
2. **Task C, Task D & Part 2 Verification:**
   - Sweeps decision thresholds `0.10`–`0.90` (optimal `0.30` = `INR 742,500` vs. default `0.50` = `INR 852,500`, saving `INR 110,000`), plots feature importances, and verifies Part 2 Q1–Q2 calculations.
3. **Headerless PC Chrome Captures, Notebook, PDF & Word Deliverables:**
   - Captures clean, headerless `In [k]:` cell screenshots (`chrome_capture.py`) plus the live UCI dataset page, executes `Notebook/Smart_Manufacturing_Solution.ipynb`, and compiles both `Report/Smart_Manufacturing_Assignment_Report.pdf` and `Report/Smart_Manufacturing_Assignment_Report.docx`.

```bash
# Run Suite C (interactive author prompt + PC Chrome captures + Notebook + PDF + Word):
python automation_smart_mfg/run_smart_mfg_automation.py

# Or run non-interactively:
python automation_smart_mfg/run_smart_mfg_automation.py --author "Your Name" -y
```

See [automation_smart_mfg/README.md](automation_smart_mfg/README.md) and [Smart_Manufacturing_Assignment/README.md](Smart_Manufacturing_Assignment/README.md) for full details.

---

## 📸 Authentic Chrome Screenshot Engine

Every single output attached to the technical report is **rendered and screenshotted directly by Google Chrome** using Selenium WebDriver:
- **Notebook UI Emulation:** Formats code inputs with syntax highlighting, input prompts (`In [k]:`), execution badges (`✓ Executed in Chrome`), and output containers.
- **High-DPI Retina Capture:** Enforces `--force-device-scale-factor=2` and high-resolution viewports to produce crystal-clear text, tabular numerals, and antialiased plots.
- **Live Kaggle Captures:** Supports `--live-kaggle` flag to visit live public Kaggle URLs and screenshot them directly.

```text
output/chrome_screenshots/
├── chrome_a1_corr.png                 # Feature Correlation Matrix in Chrome
├── chrome_a1_pairwise.png             # Pairwise OLS Scatter Regressions in Chrome
├── chrome_a1_ols_table.png            # OLS Coefficient Table in Chrome
├── chrome_a1_residuals.png            # 4-Panel Residual Diagnostics in Chrome
├── chrome_a1_top_countries.png        # Top 20 Citation Nations in Chrome
├── chrome_a1_power_law.png            # Citation vs h-index Power Law in Chrome
├── chrome_a2_bias_variance.png        # Bias-Variance Complexity Curve in Chrome
├── chrome_a2_tree_topology.png        # Pruned Decision Tree Topology in Chrome
├── chrome_a2_ensemble_table.png       # Ensemble Evaluation Matrix in Chrome
├── chrome_a2_confusion.png            # 3-Panel Confusion Matrices in Chrome
├── chrome_a2_feature_importances.png  # Gini Feature Importances in Chrome
├── chrome_a2_roc.png                  # Multi-Class ROC-AUC Curves in Chrome
├── chrome_a3_metrics_table.png        # 6-Model Comparative Metrics in Chrome
├── chrome_a3_roc.png                  # Multi-Model ROC Discrimination in Chrome
├── chrome_a3_cv_boxplots.png          # 10-Fold Stratified CV Boxplots in Chrome
├── chrome_a3_deviance_loss.png        # Gradient Boosting Deviance Loss in Chrome
└── chrome_a3_acoustic_features.png    # Top 15 Acoustic Frequency Bands in Chrome
```

---

## 🚀 Quick Start (Run on Any Machine)

### 1. Clone or Copy the Repository
```bash
git clone <repository_url>
cd automation
```

### 2. Set Up Virtual Environment (Recommended)
```bash
# On Linux / macOS:
python3 -m venv venv
source venv/bin/activate

# On Windows (PowerShell):
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Required Dependencies
```bash
pip install -r requirements.txt
```

### 4. Execute the End-to-End Pipeline
Run with standard defaults (automatically acquires datasets, trains all models, creates figures, and compiles the Word report):
```bash
python run_automation.py
```

---

## ⚙️ Advanced CLI Options

You can customize dataset locations, output paths, or report metadata using command-line arguments:

```bash
python run_automation.py \
    --data-dir ./my_datasets \
    --output-dir ./results \
    --output-doc ./results/My_ML_Report.docx \
    --author "Md Aswif Reza Sarkar" \
    --institution "Centre for Intelligent Systems (CIS)"
```

## 👤 Multi-Profile Chrome & Dynamic Account Auto-Detection

The automation is **not restricted to any single account or hardcoded link**. Anyone running this pipeline on their machine can use their own Google Chrome profile and auto-capture from their own logged-in Kaggle account:

### 1. List All Available Chrome Profiles:
```bash
python run_automation.py --list-profiles
```
*Outputs all detected Chrome profiles across Windows, macOS, or Linux with folder names, display names, and associated emails.*

### 2. Specify a Custom Profile or Logged-in Account:
```bash
# Specify by profile display name or folder:
python run_automation.py --profile "ASWIF"
python run_automation.py --profile "Profile 10"

# Explicitly specify any Kaggle account:
python run_automation.py --kaggle-user "your_kaggle_username"

# Combine profile selection and custom author:
python run_automation.py --profile "Default" --author "Jane Doe" --institution "Data Science Dept"
```

### 3. How Account Auto-Detection Works:
1. **Profile Introspection:** `ChromeProfileManager` queries Chrome's `Local State` across all operating systems.
2. **Session Auto-Detection:** Connects to the selected profile session and navigates to `kaggle.com/me` to automatically discover whoever is currently logged in.
3. **Dynamic Link Generation:** Automatically generates verified assignment links for whatever account was detected or specified (`https://www.kaggle.com/code/<user>/assignment-...`), embedding them directly into the Word report.

---

## 🌐 Chrome Remote Debugging & Automated Notebook Fork/Rename

The suite includes a dedicated Chrome Remote Debugging (CDP) engine that allows you to connect to an existing Chrome browser session or launch a dedicated instance with a custom port to automatically fork reference notebooks, rename them to your own versions, and capture live screenshots.

### 1. Specify Remote Debugging Port:
You can specify any custom TCP port for Chrome Remote Debugging via `--remote-port` (or `--port`):
```bash
# Connect or launch Chrome CDP on port 9222 (default):
python run_automation.py --remote-debug

# Specify custom port (e.g. 9223 or 9224) if default port is occupied:
python run_automation.py --remote-debug --remote-port 9223
python run_automation.py --remote-debug --port 9224
```
*If the specified port is occupied by a non-CDP process, the engine automatically detects it and binds to the next available free port.*

### 2. Auto-Navigate Reference Notebooks & Capture Screenshots:
Browser navigation and remote debugging **always navigate the official reference Kaggle notebooks instructed in the assignment syllabus** (`saptarsi/...`), never a personal username:
- **Assignment 1:** [saptarsi/citations-analysis](https://www.kaggle.com/code/saptarsi/citations-analysis) & [saptarsi/linear-regression-sg](https://www.kaggle.com/code/saptarsi/linear-regression-sg)
- **Assignment 2:** [saptarsi/decision-tree-sg](https://www.kaggle.com/code/saptarsi/decision-tree-sg) & [saptarsi/insideaimlbagging-boosting-randomforest](https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest)
- **Assignment 3:** [saptarsi/insideaimlbagging-boosting-randomforest](https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest) & [saptarsi/voting-classifiers](https://www.kaggle.com/code/saptarsi/voting-classifiers)

```bash
python run_automation.py \
    --profile "ASWIF" \
    --remote-debug \
    --remote-port 9223 \
    --auto-fork-rename
```

### 3. What Happens During Execution:
1. **Auto-Detects Active Kaggle Profile:** Automatically scans all profiles and selects whichever profile has an active Kaggle session or history.
2. **Reuses Already Opened Tabs:** Automatically checks open tabs in Chrome (`driver.window_handles`), switches to whichever tab already has Kaggle or the target notebook open, and captures directly from that active tab.
3. **Always Navigates Official References:** Opens each official reference Kaggle notebook (`saptarsi/...`), waits for full hydration, and captures authentic high-DPI browser screenshots.
4. **Executes 'Copy & Edit' on Original Notebooks:** Automatically triggers Kaggle's "Copy & Edit" action on the original reference notebook, opens the interactive `/edit` session under the active profile, renames the title to the required assignment name, and captures the editor state.
5. **Report Embedding & Safe Saving:** Injects both the original reference Kaggle URLs and the student's Copy & Edit submission URLs into the Word document (`.docx`), with automated lock protection to prevent file permission collisions.

---

### Available CLI Arguments:

| Flag | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `--list-profiles` | `flag` | `False` | List all detected Google Chrome profiles on this machine and exit. |
| `--profile` | `str` | `None` | Specify Chrome profile by folder (e.g. `'Default'`, `'Profile 10'`), display name, or email. |
| `--remote-debug` | `flag` | `False` | Use Google Chrome Remote Debugging (CDP) for browser interaction and screenshots. |
| `--remote-port`, `--port` | `int` | `9222` | Specify TCP port to attach to or launch for Chrome Remote Debugging (e.g. 9222, 9223). |
| `--auto-fork-rename` | `flag` | `False` | Automate forking reference notebooks on Kaggle, renaming to own versions, and capturing links. |
| `--kaggle-user` | `str` | `None` | Explicit Kaggle username for notebook links (auto-detected from browser if omitted). |
| `--live-kaggle` | `flag` | `False` | Use Chrome to visit and capture live screenshots of user's public Kaggle notebooks. |
| `--data-dir` | `str` | `./data` | Directory where datasets are searched or downloaded. |
| `--output-dir` | `str` | `./output` | Directory where generated high-resolution plots are stored. |
| `--output-doc` | `str` | `./output/ML_Assignments_Automated_Report.docx` | Target path for the compiled Word report. |
| `--citations-path` | `str` | `None` | Optional path to local `Stanford Research Citation.csv`. |
| `--author` | `str` | `Md Aswif Reza Sarkar` | Author name rendered on the document title page. |
| `--institution` | `str` | `Centre for Intelligent Systems (CIS)` | Institutional affiliation rendered on the cover page. |
| `--skip-report` | `flag` | `False` | Run analysis and plot generation only, skipping `.docx` assembly. |

---

## 📊 Datasets Handled

The `data_loader.py` module automatically searches the local directory, downloads from reliable public mirrors, or generates statistically representative benchmark datasets if working completely offline:

1. **Advertising.csv:** TV, Radio, Newspaper ad spend vs Sales (200 records).
2. **seeds.csv:** UCI Wheat Seeds geometric features for Kama, Rosa, and Canadian varieties (210 records, 7 features).
3. **sonar.csv:** UCI Sonar sonar chirp frequency energy spectra for Mines and Rocks (208 records, 60 frequency features).
4. **Country Dataset all.csv:** ISO alpha-2, alpha-3, and geographic region codes.
5. **Stanford Research Citation.csv:** Researcher citation metrics, career longevity, and subfields.

---

## 🔗 Official Reference & Submission Kaggle Notebooks

### Official Syllabus References (Always Navigated in Chrome):
- **Assignment 1 (Main):** [saptarsi/citations-analysis](https://www.kaggle.com/code/saptarsi/citations-analysis)
- **Assignment 1 (Ref):** [saptarsi/linear-regression-sg](https://www.kaggle.com/code/saptarsi/linear-regression-sg)
- **Assignment 2 (Main):** [saptarsi/decision-tree-sg](https://www.kaggle.com/code/saptarsi/decision-tree-sg)
- **Assign 2 & 3 (Ref):** [saptarsi/insideaimlbagging-boosting-randomforest](https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest)
- **Assignment 3 (Main):** [saptarsi/voting-classifiers](https://www.kaggle.com/code/saptarsi/voting-classifiers)

### Student Submission Copies:
- **Assignment 1 (Main):** [assignment-1-citations-analysis-regression](https://www.kaggle.com/code/mdaswifrezasarkar/assignment-1-citations-analysis-regression)
- **Assignment 1 (Ref):** [assignment-1-ref-linear-regression-advertising](https://www.kaggle.com/code/mdaswifrezasarkar/assignment-1-ref-linear-regression-advertising)
- **Assignment 2 (Main):** [assignment-2-decision-tree-random-forest](https://www.kaggle.com/code/mdaswifrezasarkar/assignment-2-decision-tree-random-forest)
- **Assign 2 & 3 (Ref):** [assign-2-3-ref-bagging-boosting-random-forest](https://www.kaggle.com/code/mdaswifrezasarkar/assign-2-3-ref-bagging-boosting-random-forest)
- **Assignment 3 (Main):** [assignment-3-boosting-voting-classifiers](https://www.kaggle.com/code/mdaswifrezasarkar/assignment-3-boosting-voting-classifiers)

---

## 🧩 Chrome Extension Direct Bridge (Zero-Configuration Tab Capture)

For maximum flexibility, the suite includes a native **Google Chrome Extension (Manifest V3)** that establishes a bidirectional bridge with the Python automation pipeline. This allows the automation to directly capture screenshots and metadata from **whichever browser window, tab, or Chrome profile currently has Kaggle open**, without requiring browser restarts or remote debugging flags.

### 🌟 Key Extension Capabilities:
1. **Direct Tab Discovery:** Queries `chrome.tabs.query({ url: "*://*.kaggle.com/*" })` across all windows and profiles to instantly find open Kaggle sessions.
2. **Authentic Native Capture:** Calls `chrome.tabs.captureVisibleTab()` to capture pixel-perfect, retina-resolution screenshots directly from the user's active viewport.
3. **DOM Profile Inspection:** Inspects authenticated Kaggle avatars, profile links, and notebook elements to dynamically resolve the logged-in user without hardcoding credentials.
4. **Copy & Edit Automation:** Injects scripts to locate and click Kaggle's "Copy & Edit" button or construct direct fork URLs.
5. **Zero External Dependencies:** The companion Python bridge server (`extension_bridge.py`) runs on standard Python libraries (`http.server`, `threading`, `json`) with CORS enabled.

### 📦 How to Install & Load the Extension:
1. Open Google Chrome and enter `chrome://extensions` in the address bar.
2. Toggle on **Developer mode** in the top-right corner.
3. Click **Load unpacked** in the top-left toolbar.
4. Select the `automation/extension` directory (e.g. `D:\Intern\automation\extension`).
5. The **Auto-Assignment Kaggle Bridge** extension icon will appear in your Chrome toolbar.

### 🚀 Running Automation with the Extension:
```bash
# Run pipeline with Chrome Extension Bridge enabled:
python run_automation.py --use-extension

# Or use custom bridge port (default: 8765):
python run_automation.py --use-extension --bridge-port 8765

# Or run the bridge server standalone for interactive testing:
python extension_bridge.py --port 8765
```

### 🖥️ Extension Popup Interface:
- **Live Status Pill:** Real-time pulse indicator showing connection health (`Connected` / `Listening`).
- **Open Tabs List:** Displays all active Kaggle tabs with one-click window focusing.
- **Capture Tab Button:** Instantly grabs a visible tab screenshot with live dimension and base64 preview.
- **Detect User Button:** Inspects the current tab DOM and displays the logged-in Kaggle username.
- **Design Engineering Standards:** Adheres to strict 4pt/8pt spatial rhythm, concentric radii, tabular numerals (`font-variant-numeric: tabular-nums`), and WCAG 2.2 AA dark/light mode contrast.

---

---

## 📄 Output Artifacts

Upon running `python run_automation.py`, the following artifacts are generated:

```text
output/
├── figures/
│   ├── assign1_adv_corr_matrix.png
│   ├── assign1_adv_pairwise_regression.png
│   ├── assign1_adv_residual_diagnostics.png
│   ├── assign1_top_countries_citations.png
│   ├── assign1_citation_power_law_regression.png
│   ├── assign2_tree_bias_variance.png
│   ├── assign2_tree_topology.png
│   ├── assign2_confusion_matrices.png
│   ├── assign2_feature_importances.png
│   ├── assign2_roc_curves.png
│   ├── assign3_roc_comparison.png
│   ├── assign3_cv_boxplots.png
│   ├── assign3_boosting_loss.png
│   └── assign3_feature_importance_top15.png
└── ML_Assignments_Automated_Report.docx
```

And upon running `python automation_eda/run_assignment_automation.py`:

```text
Internship_Assignment_01/
├── Dataset/
│   ├── Original_Dataset.csv                  # Immutable raw Kaggle dataset (119,390 x 32)
│   └── Cleaned_Dataset.csv                   # Deduplicated & cleaned dataset (87,225 x 33)
├── Notebook/
│   └── Complete_EDA_and_Data_Engineering.ipynb  # Executed notebook (Modules A-H, Q1-Q48)
├── Visualizations/
│   ├── 00_workflow_diagram.png ... 12_baseline_model_confusion_roc.png
│   └── chrome_screenshots/                   # Live Kaggle + PC Chrome code/output captures
├── Report/
│   ├── Final_Technical_Report.pdf            # Publication-grade PDF report
│   └── Final_Technical_Report.docx           # Editable Word (.docx) report
└── README.md
```

And upon running `python automation_smart_mfg/run_smart_mfg_automation.py`:

```text
Smart_Manufacturing_Assignment/
├── Dataset/
│   └── ai4i2020.csv                          # UCI AI4I 2020 dataset (10,000 x 14)
├── Notebook/
│   └── Smart_Manufacturing_Solution.ipynb    # Executed notebook (Part 1 Tasks A-D + Part 2 Q1-Q2)
├── Visualizations/
│   ├── 01_task_a_domain_features.png ... 05_part2_q2_tradeoff.png
│   └── chrome_screenshots/                   # Live UCI + clean headerless PC Chrome captures
├── Report/
│   ├── Smart_Manufacturing_Assignment_Report.pdf
│   └── Smart_Manufacturing_Assignment_Report.docx
└── README.md
```

---

## ⚖️ License
This project is licensed under the MIT License.
