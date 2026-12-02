# Smart Manufacturing: Predictive Maintenance & Operational Decision Policy

**Author:** Md Aswif Reza Sarkar  
**Dataset:** [AI4I 2020 Predictive Maintenance Dataset (UCI)](https://archive.ics.uci.edu/ml/machine-learning-databases/00601/ai4i2020.csv)  

## Folder Contents
- `Dataset/ai4i2020.csv` — Original UCI AI4I 2020 dataset (10,000 × 14)
- `Notebook/Smart_Manufacturing_Solution.ipynb` — Executed solution notebook (Part 1 Tasks A–D + Part 2 Exam Q1–Q2)
- `Visualizations/` — Analytical plots (`01_...` to `05_...`) and PC Chrome screenshots (`chrome_screenshots/`)
- `Report/Smart_Manufacturing_Assignment_Report.pdf` & `.docx` — Technical deliverables

## Key Empirical Results
- **Best Model:** `XGBoost` (`PR-AUC = 0.8775`, `ROC-AUC = 0.9752`)
- **Optimal Threshold:** `0.30` (`INR 742,500` vs Default `0.50` = `INR 852,500`, saving `INR 110,000`)
