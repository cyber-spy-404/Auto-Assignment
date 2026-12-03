# Assignment 01: End-to-End Data Acquisition, Data Cleaning, Exploratory Data Analysis & Machine Learning Readiness

**Author:** Md Aswif Reza Sarkar  
**Kaggle Profile:** https://www.kaggle.com/mdaswifrezasarkar  
**Dataset:** [Hotel Booking Demand](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand)  
**Original Authors:** Jesse Mostipak (Original study: Nuno Antonio, Ana Almeida, & Luis Nunes, 2019)  
**License:** Attribution 4.0 International (CC BY 4.0)  
**Download Date:** 2026-12-03  

---

## Folder Structure

```text
Internship_Assignment_01/
├── Dataset/
│   ├── Original_Dataset.csv                  # Immutable raw Kaggle dataset (119,390 x 32)
│   └── Cleaned_Dataset.csv                   # Deduplicated & cleaned dataset (87,225 x 33)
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

- **Python:** 3.15.2
- **Core Libraries:** `pandas==3.1.1`, `numpy==2.5.4`, `scikit-learn==1.9.1`, `matplotlib==3.11.2`, `seaborn==0.13.2`, `scipy==1.18.1`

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
                      Model  Accuracy  Precision  Recall  F1_Score  ROC_AUC
        Logistic Regression    0.7981     0.6824  0.4985    0.5762   0.8535
Decision Tree (max_depth=8)    0.8159     0.6645  0.6687    0.6666   0.8711
      Random Forest (n=100)    0.8310     0.7682  0.5527    0.6428   0.8964
```
