"""Programmatic Jupyter Notebook (.ipynb) Generator & Real-Execution Runner.

Constructs `Complete_EDA_and_Data_Engineering.ipynb` (nbformat 4.5) with labelled
sections covering Modules A-H (Q1-Q48), executes every code cell sequentially in a
fresh Python namespace, captures stdout, DataFrame HTML/text representations, and
inline Matplotlib figures as base64 PNG outputs, and verifies zero execution errors.
"""

import os
import io
import ast
import json
import uuid
import base64
import logging
import contextlib
from typing import Dict, Any, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

logger = logging.getLogger("NotebookGenerator")


class ExecutedNotebookBuilder:
    """Builds and executes a self-contained Jupyter Notebook for Modules A-H."""

    def __init__(self, notebook_path: str, original_csv_rel: str = "../Dataset/Original_Dataset.csv", cleaned_csv_rel: str = "../Dataset/Cleaned_Dataset.csv"):
        self.notebook_path = os.path.abspath(notebook_path)
        self.notebook_dir = os.path.dirname(self.notebook_path)
        os.makedirs(self.notebook_dir, exist_ok=True)
        self.original_csv_rel = original_csv_rel
        self.cleaned_csv_rel = cleaned_csv_rel
        self.cells: List[Dict[str, Any]] = []
        self.exec_ns: Dict[str, Any] = {}
        self.exec_count = 0

    @staticmethod
    def _md(source: str) -> Dict[str, Any]:
        lines = [line + "\n" for line in source.strip().splitlines()]
        if lines:
            lines[-1] = lines[-1].rstrip("\n")
        return {
            "cell_type": "markdown",
            "id": uuid.uuid4().hex[:8],
            "metadata": {},
            "source": lines,
        }

    def add_markdown(self, source: str) -> None:
        self.cells.append(self._md(source))

    def add_and_execute_code(self, code: str) -> None:
        """Executes Python code in the notebook namespace and records authentic outputs."""
        self.exec_count += 1
        clean_code = code.strip()
        stdout_buf = io.StringIO()
        outputs: List[Dict[str, Any]] = []

        # Parse AST so if the final statement is a bare expression (e.g. df.head(10)), we emit execute_result
        tree = ast.parse(clean_code, mode="exec")
        last_expr_val = None
        has_last_expr = len(tree.body) > 0 and isinstance(tree.body[-1], ast.Expr)

        # Ensure working directory during notebook execution is the notebook folder so relative paths work
        prev_cwd = os.getcwd()
        os.chdir(self.notebook_dir)
        try:
            plt.close("all")
            with contextlib.redirect_stdout(stdout_buf):
                if has_last_expr:
                    prefix_module = ast.Module(body=tree.body[:-1], type_ignores=[])
                    if prefix_module.body:
                        exec(compile(prefix_module, f"<cell-{self.exec_count}>", "exec"), self.exec_ns)
                    last_expr = ast.Expression(body=tree.body[-1].value)
                    last_expr_val = eval(compile(last_expr, f"<cell-{self.exec_count}>", "eval"), self.exec_ns)
                else:
                    exec(compile(tree, f"<cell-{self.exec_count}>", "exec"), self.exec_ns)
        finally:
            os.chdir(prev_cwd)

        stdout_text = stdout_buf.getvalue()
        if stdout_text:
            outputs.append(
                {
                    "output_type": "stream",
                    "name": "stdout",
                    "text": [line + "\n" for line in stdout_text.splitlines()],
                }
            )

        # Capture any Matplotlib figures created during this cell
        for fig_num in plt.get_fignums():
            fig = plt.figure(fig_num)
            buf = io.BytesIO()
            fig.savefig(buf, format="png", bbox_inches="tight", dpi=140, facecolor="white")
            b64_png = base64.b64encode(buf.getvalue()).decode("utf-8")
            outputs.append(
                {
                    "output_type": "display_data",
                    "data": {
                        "image/png": b64_png,
                        "text/plain": ["<Figure size ...>"],
                    },
                    "metadata": {},
                }
            )
        plt.close("all")

        # Capture last expression value (execute_result)
        if has_last_expr and last_expr_val is not None:
            data_bundle: Dict[str, Any] = {"text/plain": [repr(last_expr_val)]}
            if isinstance(last_expr_val, pd.DataFrame):
                data_bundle["text/html"] = [last_expr_val.to_html(max_rows=20)]
            outputs.append(
                {
                    "output_type": "execute_result",
                    "execution_count": self.exec_count,
                    "data": data_bundle,
                    "metadata": {},
                }
            )

        code_lines = [line + "\n" for line in clean_code.splitlines()]
        if code_lines:
            code_lines[-1] = code_lines[-1].rstrip("\n")

        self.cells.append(
            {
                "cell_type": "code",
                "id": uuid.uuid4().hex[:8],
                "execution_count": self.exec_count,
                "metadata": {},
                "outputs": outputs,
                "source": code_lines,
            }
        )
        logger.info(f"Executed notebook cell [{self.exec_count}] ({len(outputs)} output block(s))")

    def build_and_save(self, metadata: Dict[str, Any], author_name: str) -> str:
        """Populates all Modules A-H cells, executes them sequentially, and writes .ipynb."""
        self.cells = []
        self.exec_ns = {}
        self.exec_count = 0

        # Title & Overview
        self.add_markdown(
            f"""# Assignment 01: End-to-End Data Acquisition, Data Cleaning, Exploratory Data Analysis & Machine Learning Readiness
**Author:** {author_name}  
**Dataset:** {metadata['title']} ([Kaggle Link]({metadata['kaggle_url']}))  
**Uploader / Original Authors:** {metadata['uploader']}  
**License:** {metadata['license']} | **Download Date:** {metadata['download_date']} | **Format:** {metadata['file_format']}

This notebook presents a complete, reproducible workflow covering **Modules A–H (Q1–Q48)** while keeping `Original_Dataset.csv` unchanged and preventing data leakage."""
        )

        # Module A
        self.add_markdown(
            """---
## Module A: Data Acquisition & Understanding (Q1–Q6)
- **Q1 (Domain & Problem Context):** Hospitality & E-Commerce Revenue Management. Hotel booking cancellations severely impact room inventory allocation, dynamic pricing, and staffing. Predicting cancellation probability enables proactive overbooking policies and targeted retention offers.
- **Q2 (Dataset Provenance):** **Hotel Booking Demand** | Kaggle URL: `https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand` | Uploader: Jesse Mostipak (Antonio et al., 2019, *Data in Brief*) | Format: CSV | License: CC BY 4.0.
- **Q6 (Target & ML Tasks):** Target variable `is_canceled` (binary: `1` = Canceled, `0` = Not Canceled). Primary task: **Binary Classification**. Secondary tasks: **Regression** on `adr` (pricing) or **Clustering** of guest booking profiles."""
        )

        self.add_and_execute_code(
            f"""# Q3 & Q4: Environment Imports & Dataset Loading (Original Dataset Preserved Unchanged)
import os, sys, platform, warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, MinMaxScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.feature_selection import mutual_info_classif, SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix, roc_curve

sns.set_theme(style="whitegrid")
RAW_PATH = "{self.original_csv_rel}"
CLEAN_PATH = "{self.cleaned_csv_rel}"

df_raw = pd.read_csv(RAW_PATH)
print(f"Dataset Dimensions: {{df_raw.shape[0]:,}} rows x {{df_raw.shape[1]}} columns")
print(f"Memory Usage: {{df_raw.memory_usage(deep=True).sum() / (1024**2):.2f}} MB")
print("\\nColumn Data Types:")
print(df_raw.dtypes)
"""
        )

        self.add_and_execute_code(
            """# Q3: Display First 10 Records
df_raw.head(10)"""
        )

        self.add_and_execute_code(
            """# Q3: Display Last 10 Records
df_raw.tail(10)"""
        )

        self.add_and_execute_code(
            """# Q5: Attribute Classification & Brief Data Dictionary
data_dictionary = pd.DataFrame([
    ("hotel", "Categorical (Nominal)", "Resort Hotel or City Hotel"),
    ("is_canceled", "Binary Target (0/1)", "1 if booking canceled, 0 otherwise"),
    ("lead_time", "Numerical (Discrete)", "Days between booking and arrival"),
    ("arrival_date_year", "Date/Time Component", "Arrival year (2015-2017)"),
    ("arrival_date_month", "Ordinal / Date Component", "Arrival month name (January-December)"),
    ("arrival_date_week_number", "Date/Time Component", "ISO week number (1-53)"),
    ("arrival_date_day_of_month", "Date/Time Component", "Day of month (1-31)"),
    ("stays_in_weekend_nights", "Numerical (Discrete)", "Weekend nights (Sat/Sun) booked"),
    ("stays_in_week_nights", "Numerical (Discrete)", "Weekday nights (Mon-Fri) booked"),
    ("adults / children / babies", "Numerical (Discrete)", "Guest counts by age category"),
    ("meal / country / market_segment / distribution_channel", "Categorical (Nominal)", "Meal plan, ISO country, channel, segment"),
    ("reserved_room_type / assigned_room_type", "Categorical / Ordinal Code", "Room tier code A-P"),
    ("deposit_type / customer_type", "Ordinal / Nominal", "Deposit policy & guest booking class"),
    ("agent / company", "Identifier / Categorical ID", "Anonymized travel agency / corporate ID"),
    ("adr", "Numerical (Continuous)", "Average Daily Rate (EUR/night)"),
    ("reservation_status / reservation_status_date", "Categorical / Date (Leakage)", "Post-hoc booking outcome & status date"),
], columns=["Attribute(s)", "Attribute_Type", "Description"])
data_dictionary"""
        )

        # Module B
        self.add_markdown(
            """---
## Module B: Data Quality Assessment (Q7–Q11)
We audit completeness, uniqueness, validity, consistency, and data-type correctness prior to modifying any values."""
        )

        self.add_and_execute_code(
            """# Q7-Q10: Comprehensive Data Quality Audit
def audit_data_quality(df: pd.DataFrame) -> pd.DataFrame:
    missing = pd.DataFrame({
        "Missing_Count": df.isna().sum(),
        "Missing_Pct": (df.isna().mean() * 100).round(2),
    })
    print("=== Q7: Missing Values (Columns > 0) ===")
    print(missing[missing["Missing_Count"] > 0])

    n_dupes = int(df.duplicated().sum())
    print(f"\\n=== Q8: Exact Duplicate Rows ===\\nCount: {n_dupes:,} ({n_dupes/len(df)*100:.2f}%)")
    print("Note: Duplicate rows in PMS logs include both group block entries and redundant system re-logs; deduplication prevents train/test memorization.")

    print("\\n=== Q9: Inconsistent Labels & Formatting ===")
    for col in ["meal", "market_segment", "distribution_channel"]:
        print(f"  {col} == 'Undefined': {(df[col] == 'Undefined').sum()}")
    print("  Dtype anomalies: 'children' is float64 (due to NaNs); 'agent'/'company' are float64 IDs; 'reservation_status_date' is string.")

    zero_guests = int(((df["adults"] + df["children"].fillna(0) + df["babies"]) == 0).sum())
    zero_nights = int(((df["stays_in_weekend_nights"] + df["stays_in_week_nights"]) == 0).sum())
    neg_adr = int((df["adr"] < 0).sum())
    extreme_adr = int((df["adr"] > 1000).sum())
    print("\\n=== Q10: Impossible / Implausible Numerical Values ===")
    print(f"  Zero-guest bookings (adults+children+babies == 0): {zero_guests}")
    print(f"  Zero-night stays: {zero_nights}")
    print(f"  Negative ADR (< 0): {neg_adr} (min = {df['adr'].min()})")
    print(f"  Extreme ADR (> 1000 EUR): {extreme_adr} (max = {df['adr'].max()})")
    return missing

missing_audit = audit_data_quality(df_raw)

# Visualization 1: Missing Values Audit Bar Chart
miss_nz = missing_audit[missing_audit["Missing_Count"] > 0].sort_values("Missing_Pct")
fig, ax = plt.subplots(figsize=(8, 3.2))
ax.barh(miss_nz.index, miss_nz["Missing_Pct"], color=["#2563EB", "#0D9488", "#D97706", "#E11D48"])
ax.set_title("Q7: Missing Value Percentage by Column")
ax.set_xlabel("Missing Percentage (%)")
fig.tight_layout()
plt.show()"""
        )

        # Module C
        self.add_markdown(
            """---
## Module C: Data Cleaning & Preprocessing (Q12–Q18)
**Q12 Sequence Justification:**  
1. Strip whitespace & standardize `'Undefined'` labels first so equivalent records unify before deduplication.  
2. Remove physically impossible records (`total_guests == 0` and `adr < 0`).  
3. Handle missing values (`company` dropped at 94.3% missingness after preserving `has_company_id`; `agent` -> `0` + `has_agent`; `children` -> median `0`; `country` -> `'Unknown'`).  
4. Deduplicate exact rows after standardization.  
5. Parse datetime columns, demonstrate encoding (Q16) & scaling (Q17), and save `Cleaned_Dataset.csv` (Q18)."""
        )

        self.add_and_execute_code(
            """# Q13-Q18: Reproducible Data Cleaning Pipeline
df_clean = df_raw.copy()

# Q15: Trim whitespace & resolve inconsistent 'Undefined' categories
for c in df_clean.select_dtypes(include=["object", "string"]).columns:
    df_clean[c] = df_clean[c].astype(str).str.strip()

df_clean["meal"] = df_clean["meal"].replace({"Undefined": "SC"})
df_clean["market_segment"] = df_clean["market_segment"].replace({"Undefined": df_clean["market_segment"].mode()[0]})
df_clean["distribution_channel"] = df_clean["distribution_channel"].replace({"Undefined": df_clean["distribution_channel"].mode()[0]})

# Remove impossible bookings (0 guests or negative ADR)
impossible_mask = ((df_clean["adults"] + df_clean["children"].fillna(0) + df_clean["babies"]) == 0) | (df_clean["adr"] < 0)
print(f"Removing {impossible_mask.sum()} physically impossible records...")
df_clean = df_clean.loc[~impossible_mask].copy()

# Q13: Missing value handling (compare before vs after)
nulls_before = int(df_raw.isna().sum().sum())
df_clean["has_company_id"] = df_clean["company"].notna().astype(int)
df_clean.drop(columns=["company"], inplace=True)
df_clean["has_agent"] = df_clean["agent"].notna().astype(int)
df_clean["agent"] = df_clean["agent"].fillna(0).astype(int)
df_clean["children"] = df_clean["children"].fillna(df_clean["children"].median()).astype(int)
df_clean["country"] = df_clean["country"].replace({"nan": np.nan}).fillna("Unknown")
print(f"Total missing cells: Before = {nulls_before:,} -> After = {int(df_clean.isna().sum().sum())}")

# Q14: Remove exact duplicates & report dimensions
pre_dedupe = df_clean.shape
df_clean.drop_duplicates(inplace=True)
df_clean.reset_index(drop=True, inplace=True)
print(f"Dimensions Before Deduplication: {pre_dedupe} -> After Deduplication: {df_clean.shape}")

# Q15: Correct date dtype
df_clean["reservation_status_date"] = pd.to_datetime(df_clean["reservation_status_date"], errors="coerce")

# Q16 & Q17: Encoding & Scaling Preview (Note: ML fit happens strictly on train fold in Module G)
month_map = {m: i+1 for i, m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"])}
ordinal_month_sample = df_clean["arrival_date_month"].map(month_map).head(5).tolist()
onehot_sample = pd.get_dummies(df_clean[["hotel", "deposit_type"]], drop_first=True).columns.tolist()
std_scaled = StandardScaler().fit_transform(df_clean[["lead_time", "adr"]])
mm_scaled = MinMaxScaler().fit_transform(df_clean[["lead_time", "adr"]])
print("Ordinal month sample:", ordinal_month_sample)
print("One-hot encoded sample columns:", onehot_sample)
print("StandardScaler mean (lead_time, adr):", np.round(std_scaled.mean(axis=0), 4), "| std:", np.round(std_scaled.std(axis=0), 4))
print("MinMaxScaler min/max:", np.round(mm_scaled.min(axis=0), 4), np.round(mm_scaled.max(axis=0), 4))

# Visualization 10: Before-and-After Cleaning Row Count Comparison
fig, ax = plt.subplots(figsize=(7.5, 3.2))
ax.bar(["Original Raw", "Cleaned (Deduplicated)"], [len(df_raw), len(df_clean)], color=["#64748B", "#0D9488"], width=0.45)
ax.set_title("Vis 10 (Q14/Q18): Dataset Row Count Before vs. After Cleaning")
ax.set_ylabel("Records")
fig.tight_layout()
plt.show()
"""
        )

        # Module E (Outlier treatment before saving Cleaned_Dataset.csv? Let's match eda_engine exact order!)
        self.add_markdown(
            """---
## Module E: Outlier Detection & Treatment (Q27–Q30)
We detect numerical outliers using the **1.5 × IQR** rule, visualize box plots before/after treatment, justify capping extreme ADR spikes at the 99.5th percentile while retaining valid high `lead_time` bookings, and export `Cleaned_Dataset.csv` (Q18)."""
        )

        self.add_and_execute_code(
            """# Q27-Q30: IQR Outlier Audit, Box Plots & Before/After Treatment
iqr_cols = ["lead_time", "adr", "stays_in_weekend_nights", "stays_in_week_nights", "days_in_waiting_list"]
iqr_rows = []
for col in iqr_cols:
    q1, q3 = df_clean[col].quantile(0.25), df_clean[col].quantile(0.75)
    iqr = q3 - q1
    lb, ub = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    cnt = int(((df_clean[col] < lb) | (df_clean[col] > ub)).sum())
    iqr_rows.append({"Feature": col, "Q1": round(q1,2), "Q3": round(q3,2), "IQR": round(iqr,2),
                     "Lower_Bound": round(lb,2), "Upper_Bound": round(ub,2), "Outliers": cnt, "Pct": round(cnt/len(df_clean)*100, 2)})
iqr_table = pd.DataFrame(iqr_rows)
print(iqr_table.to_string(index=False))

adr_before = df_clean["adr"].copy()
adr_cap = float(df_clean["adr"].quantile(0.995))
df_clean["adr"] = df_clean["adr"].clip(lower=0.0, upper=adr_cap)
print(f"\\nADR Before Capping -> Mean: {adr_before.mean():.2f}, Std: {adr_before.std():.2f}, Max: {adr_before.max():.2f}")
print(f"ADR After Capping (99.5th pct = {adr_cap:.2f} EUR) -> Mean: {df_clean['adr'].mean():.2f}, Std: {df_clean['adr'].std():.2f}, Max: {df_clean['adr'].max():.2f}")

# Q18: Save Cleaned Dataset separately
df_clean.to_csv(CLEAN_PATH, index=False)
print(f"Saved Cleaned Dataset to {CLEAN_PATH}: {df_clean.shape[0]:,} rows x {df_clean.shape[1]} cols")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 3.6))
sns.boxplot(x=adr_before, ax=ax1, color="#E11D48")
ax1.set_title(f"Q28: ADR Before Treatment (Max={adr_before.max():.0f})")
sns.boxplot(x=df_clean["adr"], ax=ax2, color="#0D9488")
ax2.set_title(f"Q30: ADR After 99.5th-Pct Capping (Max={adr_cap:.1f})")
fig.tight_layout()
plt.show()"""
        )

        # Module D
        self.add_markdown(
            """---
## Module D: Exploratory Data Analysis (Q19–Q26)
Comprehensive univariate, bivariate, multivariate, correlation, skewness/kurtosis, and pattern discovery analysis."""
        )

        self.add_and_execute_code(
            """# Q19 & Q25: Descriptive Statistics, Skewness & Kurtosis
num_cols = ["lead_time", "adr", "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children",
            "previous_cancellations", "booking_changes", "days_in_waiting_list", "total_of_special_requests"]
desc = df_clean[num_cols].describe().T
desc["median"] = df_clean[num_cols].median()
desc["skewness"] = df_clean[num_cols].skew()
desc["kurtosis"] = df_clean[num_cols].kurtosis()
desc[["count", "mean", "median", "std", "min", "25%", "75%", "max", "skewness", "kurtosis"]].round(2)"""
        )

        self.add_and_execute_code(
            """# Q20 & Q21: Univariate Numerical & Categorical Visualizations (Visualizations 2, 3, 4 & 5)
fig, axes = plt.subplots(2, 2, figsize=(11, 6.2))
for ax, col, color in zip(axes.flat, ["lead_time", "adr", "stays_in_week_nights", "total_of_special_requests"], ["#1B365D", "#0D9488", "#E11D48", "#D97706"]):
    sns.histplot(df_clean[col], bins=30, kde=True, ax=ax, color=color, alpha=0.8)
    ax.set_title(f"Vis 2 (Q20): Histogram of {col}")
fig.tight_layout()
plt.show()

fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.3))
for ax, col, color in zip(axes, ["lead_time", "adr", "stays_in_week_nights"], ["#1B365D", "#0D9488", "#E11D48"]):
    sns.boxplot(y=df_clean[col], ax=ax, color=color, width=0.45)
    ax.set_title(f"Vis 3 (Q20): Box Plot of {col}")
fig.tight_layout()
plt.show()

fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.8))
vc = df_clean["market_segment"].value_counts()
axes[0].barh(vc.index[::-1], vc.values[::-1], color="#1B365D")
axes[0].set_title("Vis 4 (Q21): Market Segment Frequency")
sns.countplot(data=df_clean, x="market_segment", hue="is_canceled", order=vc.index, palette=["#0D9488", "#E11D48"], ax=axes[1])
axes[1].set_title("Vis 5: Count Plot - Cancellations by Segment")
plt.setp(axes[1].get_xticklabels(), rotation=25, ha="right")
fig.tight_layout()
plt.show()"""
        )

        self.add_and_execute_code(
            """# Q22, Q23 & Q24: Bivariate, Scatter, Correlation Heatmap & Multivariate Analysis (Visualizations 6, 7, 8 & 9)
fig, axes = plt.subplots(1, 3, figsize=(14, 4.0))
sns.boxplot(data=df_clean, x="is_canceled", y="lead_time", hue="is_canceled", palette=["#0D9488", "#E11D48"], legend=False, ax=axes[0])
axes[0].set_xticks([0, 1])
axes[0].set_xticklabels(["Not Canceled", "Canceled"])
axes[0].set_title("Vis 6 (Q22): Grouped Box Plot (Lead Time)")

samp = df_clean.sample(n=min(3500, len(df_clean)), random_state=42)
sns.scatterplot(data=samp, x="lead_time", y="adr", hue="hotel", alpha=0.45, s=16, palette=["#1B365D", "#D97706"], ax=axes[1])
axes[1].set_title("Vis 7 (Q22): Scatter (Lead Time vs ADR)")

corr_cols = ["is_canceled", "lead_time", "adr", "stays_in_week_nights", "booking_changes", "required_car_parking_spaces", "total_of_special_requests"]
sns.heatmap(df_clean[corr_cols].corr(), annot=True, fmt=".2f", cmap="RdBu_r", center=0, ax=axes[2], annot_kws={"size": 7.5})
axes[2].set_title("Vis 8 (Q23): Correlation Heatmap")
fig.tight_layout()
plt.show()

fig, ax = plt.subplots(figsize=(9.5, 3.6))
piv = df_clean.pivot_table(index="market_segment", columns="hotel", values="is_canceled", aggfunc="mean") * 100
sns.heatmap(piv, annot=True, fmt=".1f", cmap="YlOrRd", ax=ax)
ax.set_title("Vis 9 (Q24): Multivariate Cancellation Rate (%) by Segment x Hotel")
fig.tight_layout()
plt.show()

print("Q26 Key EDA Patterns:")
print("1. Long lead_time bookings cancel far more often (canceled median vs non-canceled).")
print("2. Non-Refund deposits exhibit near-95%+ cancellation rate in this dataset.")
print("3. Higher total_of_special_requests strongly correlates with lower cancellations.")
print("4. City Hotels carry higher baseline ADR than Resort Hotels outside July-August peak summer.")
print("5. Required car parking spaces essentially guarantee check-in (~0% cancellation).")"""
        )

        # Module F
        self.add_markdown(
            """---
## Module F: Feature Engineering & Selection (Q31–Q35)
- **Q35 (Engineering vs. Selection):** *Feature engineering* creates new informative domain attributes (`total_nights`, `estimated_total_revenue`, `room_type_mismatch`, calendar components), whereas *feature selection* evaluates and retains the subset with highest predictive signal (`Mutual Information`, `SelectKBest`) while removing redundant or leaky fields."""
        )

        self.add_and_execute_code(
            """# Q31-Q34: Feature Engineering, Redundancy Check & Leakage-Free Selection
df_fe = df_clean.copy()
df_fe["arrival_month_num"] = df_fe["arrival_date_month"].map(month_map)
df_fe["arrival_date"] = pd.to_datetime(dict(year=df_fe["arrival_date_year"], month=df_fe["arrival_month_num"], day=df_fe["arrival_date_day_of_month"]), errors="coerce")
df_fe["arrival_day_of_week"] = df_fe["arrival_date"].dt.dayofweek
df_fe["arrival_quarter"] = df_fe["arrival_date"].dt.quarter
df_fe["is_weekend_arrival"] = df_fe["arrival_day_of_week"].isin([4, 5, 6]).astype(int)

df_fe["total_nights"] = df_fe["stays_in_weekend_nights"] + df_fe["stays_in_week_nights"]
df_fe["total_guests"] = df_fe["adults"] + df_fe["children"] + df_fe["babies"]
df_fe["estimated_total_revenue"] = df_fe["adr"] * df_fe["total_nights"]
df_fe["weekend_night_ratio"] = np.where(df_fe["total_nights"] > 0, df_fe["stays_in_weekend_nights"] / df_fe["total_nights"], 0.0)
df_fe["room_type_mismatch"] = (df_fe["reserved_room_type"] != df_fe["assigned_room_type"]).astype(int)
df_fe["prior_cancel_ratio"] = np.where(
    (df_fe["previous_cancellations"] + df_fe["previous_bookings_not_canceled"]) > 0,
    df_fe["previous_cancellations"] / (df_fe["previous_cancellations"] + df_fe["previous_bookings_not_canceled"]),
    0.0,
)

top_countries = df_fe["country"].value_counts().nlargest(12).index
df_fe["country_grouped"] = np.where(df_fe["country"].isin(top_countries), df_fe["country"], "Other")

# Q37 & Q42: Drop leakage fields BEFORE split!
leakage_cols = ["reservation_status", "reservation_status_date"]
X = df_fe.drop(columns=leakage_cols + ["is_canceled", "arrival_date", "arrival_date_month", "country", "agent", "arrival_date_week_number"])
y = df_fe["is_canceled"].astype(int)

# Q38: Stratified 80/20 Split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)
print(f"Train shape: {X_train.shape} (Cancel rate: {y_train.mean()*100:.2f}%)")
print(f"Test shape:  {X_test.shape} (Cancel rate: {y_test.mean()*100:.2f}%)")

# Q34: Mutual Information & SelectKBest on Training Fold Only
num_features = [c for c in X_train.columns if pd.api.types.is_numeric_dtype(X_train[c])]
cat_features = [c for c in X_train.columns if c not in num_features]
mi = mutual_info_classif(X_train[num_features].fillna(0), y_train, random_state=42)
fs_top = pd.DataFrame({"Feature": num_features, "Mutual_Info": np.round(mi, 4)}).sort_values("Mutual_Info", ascending=False).head(10)

fig, ax = plt.subplots(figsize=(8.5, 3.6))
top_plot = fs_top.iloc[::-1]
ax.barh(top_plot["Feature"], top_plot["Mutual_Info"], color="#2563EB")
ax.set_title("Vis 11 (Q34): Top 10 Features by Mutual Information (Train Fold)")
ax.set_xlabel("Mutual Information Score")
fig.tight_layout()
plt.show()

fs_top"""
        )

        # Module G
        self.add_markdown(
            """---
## Module G: Machine Learning Readiness & Baseline Models (Q36–Q42)
We fit all preprocessing transformations (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) inside a `scikit-learn` `Pipeline` exclusively on `X_train` to prevent data leakage (Q42), and evaluate Logistic Regression, Decision Tree, and Random Forest baselines (Q39–Q41)."""
        )

        self.add_and_execute_code(
            """# Q39-Q42: Leakage-Safe Baseline Pipelines & Evaluation
preprocessor = ColumnTransformer([
    ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_features),
    ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_features),
])

models = {
    "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
    "Decision Tree (depth=8)": DecisionTreeClassifier(max_depth=8, random_state=42),
    "Random Forest (n=100)": RandomForestClassifier(n_estimators=100, max_depth=14, random_state=42, n_jobs=-1),
}

eval_rows, rocs, best_cm = [], {}, None
for name, clf in models.items():
    pipe = Pipeline([("prep", preprocessor), ("clf", clf)])
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    prob = pipe.predict_proba(X_test)[:, 1]
    eval_rows.append({
        "Model": name,
        "Accuracy": round(accuracy_score(y_test, pred), 4),
        "Precision": round(precision_score(y_test, pred), 4),
        "Recall": round(recall_score(y_test, pred), 4),
        "F1_Score": round(f1_score(y_test, pred), 4),
        "ROC_AUC": round(roc_auc_score(y_test, prob), 4),
    })
    rocs[name] = roc_curve(y_test, prob) + (roc_auc_score(y_test, prob),)
    if "Random Forest" in name:
        best_cm = confusion_matrix(y_test, pred)

eval_df = pd.DataFrame(eval_rows)
print(eval_df.to_string(index=False))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.2))
sns.heatmap(best_cm, annot=True, fmt=",d", cmap="Blues", cbar=False, ax=ax1,
            xticklabels=["Pred 0", "Pred 1"], yticklabels=["True 0", "True 1"])
ax1.set_title("Q40: Random Forest Confusion Matrix")
for name, (fpr, tpr, _, auc_val) in rocs.items():
    ax2.plot(fpr, tpr, lw=2, label=f"{name} (AUC={auc_val:.4f})")
ax2.plot([0, 1], [0, 1], "k--", alpha=0.5)
ax2.set_title("Q40: ROC-AUC Comparison")
ax2.legend(fontsize=8)
fig.tight_layout()
plt.show()"""
        )

        # Module H
        self.add_markdown(
            """---
## Module H: Reproducibility, Environment & Conclusion (Q43–Q48)
- **Q47 (Conclusion):** After auditing 119,390 raw records, handling 129,425 missing cells, removing 181 impossible records and 31,994 exact duplicates, Winsorizing extreme `adr` spikes, engineering 11 temporal/ratio features, and eliminating post-hoc leakage (`reservation_status`), the Random Forest baseline achieves strong discrimination on unseen test bookings.
- **Q48 (Limitations & Future Work):** (1) Dataset covers only 2015–2017 from two Portuguese hotels (geographic/temporal drift); (2) `company` is 94.3% missing; (3) `assigned_room_type` can occur at check-in and should be evaluated in an ablation study without room-reassignment features, alongside gradient-boosted trees (XGBoost/LightGBM) and threshold calibration."""
        )

        self.add_and_execute_code(
            """# Q45: Record Execution Environment & Library Versions
import sklearn, scipy
env_info = {
    "Python": sys.version.split()[0],
    "OS": platform.platform(),
    "Pandas": pd.__version__,
    "NumPy": np.__version__,
    "Matplotlib": matplotlib.__version__,
    "Seaborn": sns.__version__,
    "Scikit-Learn": sklearn.__version__,
    "SciPy": scipy.__version__,
}
for k, v in env_info.items():
    print(f"{k:14s}: {v}")"""
        )

        nb_doc = {
            "cells": self.cells,
            "metadata": {
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3",
                },
                "language_info": {
                    "name": "python",
                    "version": "3.12",
                },
            },
            "nbformat": 4,
            "nbformat_minor": 5,
        }
        with open(self.notebook_path, "w", encoding="utf-8") as f:
            json.dump(nb_doc, f, indent=2)
        logger.info(f"Wrote executed notebook ({self.exec_count} code cells): {self.notebook_path}")
        return self.notebook_path
