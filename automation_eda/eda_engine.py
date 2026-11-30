"""End-to-End Data Engineering, Cleaning, EDA, Feature Engineering, and ML Pipeline.

Implements Modules A through H (Questions Q1-Q48) for the Kaggle Hotel Booking Demand
dataset, generates 13 publication-grade Matplotlib/Seaborn figures, exports the cleaned
dataset (Cleaned_Dataset.csv) while preserving Original_Dataset.csv unchanged, and returns
structured empirical outputs for notebook execution, Chrome screenshotting, and PDF reporting.
"""

import os
import sys
import platform
import logging
from typing import Dict, Any, List, Tuple

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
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
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    roc_curve,
)

logger = logging.getLogger("EDAEngine")

# Unified publication visual styling
PALETTE = ["#1B365D", "#0D9488", "#E11D48", "#D97706", "#2563EB", "#64748B"]
plt.rcParams.update(
    {
        "figure.dpi": 180,
        "savefig.dpi": 220,
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "font.family": "DejaVu Sans",
    }
)


class HotelBookingEDAPipeline:
    """Executes all 48 experimental questions across Modules A-H reproducibly."""

    MONTH_ORDER = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    MONTH_TO_NUM = {m: i + 1 for i, m in enumerate(MONTH_ORDER)}

    def __init__(self, df_raw: pd.DataFrame, metadata: Dict[str, Any], viz_dir: str, cleaned_csv_path: str):
        self.df_raw = df_raw.copy()
        self.metadata = dict(metadata)
        self.viz_dir = os.path.abspath(viz_dir)
        self.cleaned_csv_path = os.path.abspath(cleaned_csv_path)
        os.makedirs(self.viz_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.cleaned_csv_path), exist_ok=True)
        self.figures: Dict[str, str] = {}
        self.results: Dict[str, Any] = {"metadata": self.metadata}

    def _save_fig(self, fig: plt.Figure, key: str, filename: str) -> str:
        path = os.path.join(self.viz_dir, filename)
        fig.savefig(path, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        self.figures[key] = path
        logger.info(f"Saved figure [{key}]: {filename}")
        return path

    # ------------------------------------------------------------------
    # Module H (Q43): End-to-End Workflow Diagram
    # ------------------------------------------------------------------
    def _plot_workflow_diagram(self) -> str:
        fig, ax = plt.subplots(figsize=(13, 4.6))
        ax.set_xlim(0, 14)
        ax.set_ylim(0, 5)
        ax.axis("off")

        stages = [
            ("1. Acquisition\n(Module A)", "Kaggle CSV\n119,390 x 32\nOriginal Frozen", "#1B365D"),
            ("2. Quality Audit\n(Module B)", "Nulls, Dupes\nUndefined, Neg ADR\nZero-Guest Rows", "#0F766E"),
            ("3. Cleaning\n(Module C)", "Impute, Dedupe\nFix Types/Labels\nCleaned CSV", "#2563EB"),
            ("4. EDA & Outliers\n(Modules D-E)", "Distributions, IQR\nWinsorize ADR\nCorrelations", "#D97706"),
            ("5. Feat Eng & Sel\n(Module F)", "Dates, Ratios\nMI & SelectKBest\nLeakage Drop", "#7C3AED"),
            ("6. ML Pipeline\n(Modules G-H)", "Stratified Split\nFit Train-Only\nLogReg/DT/RF", "#BE123C"),
        ]

        x_positions = [0.35, 2.6, 4.85, 7.1, 9.35, 11.6]
        box_w, box_h = 1.95, 2.9
        for i, ((title, body, color), x) in enumerate(zip(stages, x_positions)):
            rect = patches.FancyBboxPatch(
                (x, 1.05), box_w, box_h,
                boxstyle="round,pad=0.12,rounding_size=0.18",
                linewidth=1.5, edgecolor=color, facecolor="#F8FAFC",
            )
            ax.add_patch(rect)
            header = patches.FancyBboxPatch(
                (x, 3.15), box_w, 0.8,
                boxstyle="round,pad=0.06,rounding_size=0.14",
                linewidth=0, facecolor=color,
            )
            ax.add_patch(header)
            ax.text(x + box_w / 2, 3.55, title, ha="center", va="center", color="white", fontsize=9.2, fontweight="bold")
            ax.text(x + box_w / 2, 2.05, body, ha="center", va="center", color="#1E293B", fontsize=8.3, linespacing=1.45)

            if i < len(stages) - 1:
                ax.annotate(
                    "", xy=(x_positions[i + 1] - 0.12, 2.5), xytext=(x + box_w + 0.12, 2.5),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.5", lw=1.8, color="#475569"),
                )

        ax.text(
            7.0, 4.55,
            "End-to-End Data Engineering, EDA & Leakage-Safe ML Workflow (Hotel Booking Demand)",
            ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0F172A",
        )
        ax.text(
            7.0, 0.42,
            "All preprocessing parameters (imputation, encoding, scaling) are fit exclusively on the training fold inside scikit-learn Pipelines.",
            ha="center", va="center", fontsize=8.8, style="italic", color="#475569",
        )
        return self._save_fig(fig, "workflow_diagram", "00_workflow_diagram.png")

    # ------------------------------------------------------------------
    # Module A & B: Understanding & Data Quality Audit
    # ------------------------------------------------------------------
    def _run_module_a_b(self) -> None:
        df = self.df_raw

        # Q3, Q4: Shape, types, head/tail
        dtype_summary = pd.DataFrame(
            {
                "Column": df.columns,
                "Dtype": [str(dt) for dt in df.dtypes],
                "Non_Null": [int(df[c].notna().sum()) for c in df.columns],
                "Null_Count": [int(df[c].isna().sum()) for c in df.columns],
                "Null_Pct": [round(float(df[c].isna().mean() * 100), 2) for c in df.columns],
                "N_Unique": [int(df[c].nunique(dropna=True)) for c in df.columns],
            }
        )

        # Q5: Attribute Classification & Data Dictionary
        taxonomy_rows = [
            ("hotel", "Categorical (Nominal)", "Resort Hotel or City Hotel property type"),
            ("is_canceled", "Binary Target (0/1)", "Target: 1 if booking was canceled, 0 otherwise"),
            ("lead_time", "Numerical (Discrete)", "Days between booking date and arrival date"),
            ("arrival_date_year", "Date/Time (Component)", "Year of arrival (2015, 2016, 2017)"),
            ("arrival_date_month", "Ordinal / Date Component", "Calendar month of arrival (January-December)"),
            ("arrival_date_week_number", "Date/Time (Component)", "ISO week number of arrival year (1-53)"),
            ("arrival_date_day_of_month", "Date/Time (Component)", "Day of month of arrival (1-31)"),
            ("stays_in_weekend_nights", "Numerical (Discrete)", "Number of weekend nights (Sat/Sun) booked"),
            ("stays_in_week_nights", "Numerical (Discrete)", "Number of weekday nights (Mon-Fri) booked"),
            ("adults", "Numerical (Discrete)", "Number of adult guests"),
            ("children", "Numerical (Discrete)", "Number of children guests (has 4 NaNs -> float64)"),
            ("babies", "Numerical (Discrete)", "Number of infant guests"),
            ("meal", "Categorical (Nominal)", "Meal package (BB, FB, HB, SC, Undefined)"),
            ("country", "Categorical (Nominal)", "ISO 3166-1 alpha-3 country of origin"),
            ("market_segment", "Categorical (Nominal)", "Booking segment (Online TA, Groups, Direct, etc.)"),
            ("distribution_channel", "Categorical (Nominal)", "Booking channel (TA/TO, Direct, Corporate, GDS)"),
            ("is_repeated_guest", "Binary Flag (0/1)", "1 if returning guest, 0 otherwise"),
            ("previous_cancellations", "Numerical (Discrete)", "Prior canceled bookings by customer"),
            ("previous_bookings_not_canceled", "Numerical (Discrete)", "Prior completed bookings by customer"),
            ("reserved_room_type", "Categorical / Ordinal Code", "Anonymized room code originally reserved (A-P)"),
            ("assigned_room_type", "Categorical / Ordinal Code", "Anonymized room code actually assigned (A-P)"),
            ("booking_changes", "Numerical (Discrete)", "Count of booking modifications prior to arrival"),
            ("deposit_type", "Categorical (Ordinal/Policy)", "No Deposit, Non Refund, Refundable"),
            ("agent", "Identifier / Categorical ID", "Anonymized travel agency ID (numeric code with NaNs)"),
            ("company", "Identifier / Categorical ID", "Anonymized corporate account ID (94.3% missing)"),
            ("days_in_waiting_list", "Numerical (Discrete)", "Days booking stayed on waiting list before confirmation"),
            ("customer_type", "Categorical (Nominal)", "Transient, Transient-Party, Contract, Group"),
            ("adr", "Numerical (Continuous)", "Average Daily Rate (EUR/night = lodging revenue / nights)"),
            ("required_car_parking_spaces", "Numerical (Discrete)", "Car parking spaces requested by guest"),
            ("total_of_special_requests", "Numerical (Discrete)", "Count of special requests (high floor, crib, etc.)"),
            ("reservation_status", "Categorical (Leakage Field)", "Final status: Check-Out, Canceled, No-Show"),
            ("reservation_status_date", "Date/Time (Leakage Field)", "Date when final reservation status was recorded"),
        ]
        data_dict_df = pd.DataFrame(taxonomy_rows, columns=["Attribute", "Attribute_Type", "Description"])

        # Q7: Missing values
        missing_df = dtype_summary[dtype_summary["Null_Count"] > 0][["Column", "Null_Count", "Null_Pct"]].copy()

        # Q8: Duplicates
        n_dupes = int(df.duplicated().sum())
        dupe_pct = round(n_dupes / len(df) * 100, 2)

        # Q9: Inconsistent labels & formatting / data type issues
        str_cols = list(df.select_dtypes(include=["object", "string"]).columns)
        whitespace_issues = {c: int((df[c].dropna().astype(str) != df[c].dropna().astype(str).str.strip()).sum()) for c in str_cols}
        undefined_counts = {
            c: int((df[c] == "Undefined").sum())
            for c in ["meal", "market_segment", "distribution_channel"]
        }

        # Q10: Impossible / implausible numerical values
        zero_guests = int(((df["adults"] + df["children"].fillna(0) + df["babies"]) == 0).sum())
        zero_nights = int(((df["stays_in_weekend_nights"] + df["stays_in_week_nights"]) == 0).sum())
        neg_adr = int((df["adr"] < 0).sum())
        extreme_adr = int((df["adr"] > 1000).sum())
        min_adr = float(df["adr"].min())
        max_adr = float(df["adr"].max())
        zero_guest_examples = df[(df["adults"] + df["children"].fillna(0) + df["babies"]) == 0][
            ["hotel", "is_canceled", "adults", "children", "babies", "adr", "market_segment"]
        ].head(5)

        # Plot 01: Missing Values & Data Quality Audit
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.5))
        miss_sorted = missing_df.sort_values("Null_Pct", ascending=True)
        bars = ax1.barh(miss_sorted["Column"], miss_sorted["Null_Pct"], color=["#2563EB", "#0D9488", "#D97706", "#E11D48"])
        ax1.set_title("Q7: Missing Value Percentage by Column")
        ax1.set_xlabel("Missing Percentage (%)")
        ax1.set_xlim(0, 108)
        for bar, (_, row) in zip(bars, miss_sorted.iterrows()):
            ax1.text(bar.get_width() + 1.5, bar.get_y() + bar.get_height() / 2,
                     f"{row['Null_Pct']:.2f}% ({int(row['Null_Count']):,})", va="center", fontsize=8.5)

        anomalies = {
            "Exact Duplicates": n_dupes,
            "Undefined 'meal'": undefined_counts["meal"],
            "Zero-Night Stays": zero_nights,
            "Zero-Guest Rows": zero_guests,
            "Negative/Extreme ADR": neg_adr + extreme_adr,
        }
        a_keys = list(anomalies.keys())[::-1]
        a_vals = [anomalies[k] for k in a_keys]
        bars2 = ax2.barh(a_keys, a_vals, color="#1B365D")
        ax2.set_title("Q8-Q10: Detected Structural & Validity Anomalies")
        ax2.set_xlabel("Record Count")
        ax2.set_xlim(0, max(a_vals) * 1.24)
        for bar, val in zip(bars2, a_vals):
            ax2.text(bar.get_width() + max(a_vals) * 0.015, bar.get_y() + bar.get_height() / 2,
                     f"{val:,}", va="center", fontsize=8.5)
        fig.tight_layout()
        self._save_fig(fig, "missing_audit", "01_missing_values_audit.png")

        self.results["module_a"] = {
            "shape": df.shape,
            "memory_mb": round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2),
            "head10": df.head(10),
            "tail10": df.tail(10),
            "dtype_summary": dtype_summary,
            "data_dict": data_dict_df,
            "target_distribution": df["is_canceled"].value_counts().to_dict(),
            "target_rate": round(float(df["is_canceled"].mean() * 100), 2),
        }
        self.results["module_b"] = {
            "missing_df": missing_df,
            "n_duplicates": n_dupes,
            "duplicate_pct": dupe_pct,
            "whitespace_issues": whitespace_issues,
            "undefined_counts": undefined_counts,
            "zero_guests": zero_guests,
            "zero_nights": zero_nights,
            "neg_adr": neg_adr,
            "extreme_adr": extreme_adr,
            "min_adr": min_adr,
            "max_adr": max_adr,
            "zero_guest_examples": zero_guest_examples,
        }

    # ------------------------------------------------------------------
    # Module C & E: Data Cleaning, Preprocessing & Outlier Treatment
    # ------------------------------------------------------------------
    def _run_module_c_e(self) -> pd.DataFrame:
        df = self.df_raw.copy()
        before_shape = df.shape
        before_nulls = int(df.isna().sum().sum())
        before_adr_stats = df["adr"].describe().to_dict()

        # Step 1 (Q14): Remove exact duplicates first? Wait: justify order in Q12!
        # Order: (1) Strip whitespace & standardize labels ('Undefined' -> 'SC' for meal, mode for market_segment/channel),
        #        (2) Fix data types & impossible records (0 guests, adr < 0),
        #        (3) Handle missing values (drop 'company' 94.3% missing; impute children/country/agent),
        #        (4) Remove exact duplicate rows so identical-after-standardization rows are also caught,
        #        (5) Detect & treat extreme numerical outliers (IQR audit + Winsorize extreme adr > 99.5th pct).
        str_cols = list(df.select_dtypes(include=["object", "string"]).columns)
        for c in str_cols:
            df[c] = df[c].astype(str).str.strip()

        # Q15: Correct inconsistent category labels
        # Per Antonio et al. (2019), 'Undefined' in meal corresponds to 'SC' (no meal package / Self Catering)
        df["meal"] = df["meal"].replace({"Undefined": "SC"})
        df["market_segment"] = df["market_segment"].replace({"Undefined": df["market_segment"].mode()[0]})
        df["distribution_channel"] = df["distribution_channel"].replace({"Undefined": df["distribution_channel"].mode()[0]})

        # Q10/Q15: Remove physically impossible records (0 total guests or negative ADR)
        impossible_mask = ((df["adults"] + df["children"].fillna(0) + df["babies"]) == 0) | (df["adr"] < 0)
        n_impossible_removed = int(impossible_mask.sum())
        df = df.loc[~impossible_mask].copy()

        # Q13: Handle missing values
        # Drop 'company' (94.31% missing), create binary indicator + impute 'agent' as 0 ('No_Agent'),
        # impute 'children' with median (0 -> int64), 'country' with 'Unknown'
        df["has_company_id"] = df["company"].notna().astype(int)
        df.drop(columns=["company"], inplace=True)
        df["has_agent"] = df["agent"].notna().astype(int)
        df["agent"] = df["agent"].fillna(0).astype(int)
        df["children"] = df["children"].fillna(df["children"].median()).astype(int)
        df["country"] = df["country"].replace({"nan": np.nan}).fillna("Unknown")
        after_missing_shape = df.shape
        after_nulls = int(df.isna().sum().sum())

        # Q14: Remove duplicate records
        n_dupes_pre_drop = int(df.duplicated().sum())
        df.drop_duplicates(inplace=True)
        df.reset_index(drop=True, inplace=True)
        after_dedupe_shape = df.shape

        # Q15: Parse date/time column cleanly
        df["reservation_status_date"] = pd.to_datetime(df["reservation_status_date"], errors="coerce")

        # Q27-Q30 (Module E): IQR Outlier Detection on key numerical attributes
        iqr_cols = ["lead_time", "adr", "stays_in_weekend_nights", "stays_in_week_nights", "days_in_waiting_list"]
        iqr_rows = []
        for col in iqr_cols:
            q1 = float(df[col].quantile(0.25))
            q3 = float(df[col].quantile(0.75))
            iqr = q3 - q1
            lb = q1 - 1.5 * iqr
            ub = q3 + 1.5 * iqr
            n_out = int(((df[col] < lb) | (df[col] > ub)).sum())
            pct_out = round(n_out / len(df) * 100, 2)
            iqr_rows.append({
                "Feature": col, "Q1": round(q1, 2), "Q3": round(q3, 2), "IQR": round(iqr, 2),
                "Lower_Bound": round(lb, 2), "Upper_Bound": round(ub, 2),
                "Outlier_Count": n_out, "Outlier_Pct": pct_out,
                "Observed_Max": round(float(df[col].max()), 2),
            })
        iqr_df = pd.DataFrame(iqr_rows)

        # Before-treatment snapshot for ADR & lead_time
        adr_before_treat = df["adr"].copy()
        lead_before_treat = df["lead_time"].copy()

        # Q29: Treatment decision —
        # Cap extreme ADR errors/spikes at 99.5th percentile (preserves real luxury suite rates while eliminating 5400 EUR spike),
        # and retain valid lead_time extremes (or provide log1p companion for linear models).
        adr_cap_val = float(df["adr"].quantile(0.995))
        n_adr_capped = int((df["adr"] > adr_cap_val).sum())
        df["adr"] = df["adr"].clip(lower=0.0, upper=adr_cap_val)

        # Plot 09: Outlier IQR Before and After Treatment
        fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
        sns.boxplot(x=adr_before_treat, ax=axes[0], color="#E11D48")
        axes[0].set_title(f"Q28: ADR Before Outlier Treatment (Max = {adr_before_treat.max():.0f} EUR)")
        axes[0].set_xlabel("Average Daily Rate (EUR)")
        sns.boxplot(x=df["adr"], ax=axes[1], color="#0D9488")
        axes[1].set_title(f"Q30: ADR After 99.5th-Pct Capping (Cap = {adr_cap_val:.1f} EUR)")
        axes[1].set_xlabel("Average Daily Rate (EUR)")
        fig.tight_layout()
        self._save_fig(fig, "outlier_before_after", "09_outlier_iqr_before_after.png")

        # Plot 10: Before-and-After Cleaning Summary Comparison
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.5))
        stages = ["Original Raw", "Post-Missing & Impute", "Post-Deduplication"]
        counts = [before_shape[0], after_missing_shape[0], after_dedupe_shape[0]]
        bars = ax1.bar(stages, counts, color=["#64748B", "#2563EB", "#0D9488"], width=0.52)
        ax1.set_title("Q14/Q18: Dataset Row Count Across Cleaning Stages")
        ax1.set_ylabel("Number of Records")
        ax1.set_ylim(0, max(counts) * 1.16)
        for b, c in zip(bars, counts):
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1800, f"{c:,}", ha="center", fontsize=9, fontweight="bold")

        # Compare cancellation rate before vs after cleaning to verify class balance preservation
        rates = [self.df_raw["is_canceled"].mean() * 100, df["is_canceled"].mean() * 100]
        bars2 = ax2.bar(["Original (With Dupes)", "Cleaned (Deduplicated)"], rates, color=["#1B365D", "#D97706"], width=0.45)
        ax2.set_title("Cancellation Rate Before vs. After Cleaning")
        ax2.set_ylabel("Cancellation Rate (%)")
        ax2.set_ylim(0, 48)
        for b, r in zip(bars2, rates):
            ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.0, f"{r:.2f}%", ha="center", fontsize=9.5, fontweight="bold")
        fig.tight_layout()
        self._save_fig(fig, "cleaning_comparison", "10_cleaning_before_after_comparison.png")

        # Save Cleaned Dataset (Q18) - includes cleaned columns prior to ML-only one-hot expansion
        # Also prepare demonstration of Q16 (encoding) & Q17 (scaling) statistics
        demo_onehot = pd.get_dummies(df[["hotel", "deposit_type", "customer_type"]], drop_first=True)
        scaler_std = StandardScaler()
        scaler_mm = MinMaxScaler()
        scaled_std = scaler_std.fit_transform(df[["lead_time", "adr"]])
        scaled_mm = scaler_mm.fit_transform(df[["lead_time", "adr"]])

        df.to_csv(self.cleaned_csv_path, index=False)
        logger.info(f"Saved Cleaned_Dataset.csv: {df.shape[0]:,} rows x {df.shape[1]} cols -> {self.cleaned_csv_path}")

        self.results["module_c"] = {
            "before_shape": before_shape,
            "after_missing_shape": after_missing_shape,
            "after_dedupe_shape": after_dedupe_shape,
            "before_nulls": before_nulls,
            "after_nulls": after_nulls,
            "n_impossible_removed": n_impossible_removed,
            "n_dupes_dropped": n_dupes_pre_drop,
            "cleaned_csv_path": self.cleaned_csv_path,
            "onehot_preview_cols": list(demo_onehot.columns),
            "std_scaled_means": [round(float(x), 4) for x in scaled_std.mean(axis=0)],
            "std_scaled_stds": [round(float(x), 4) for x in scaled_std.std(axis=0)],
            "mm_scaled_mins": [round(float(x), 4) for x in scaled_mm.min(axis=0)],
            "mm_scaled_maxs": [round(float(x), 4) for x in scaled_mm.max(axis=0)],
        }
        self.results["module_e"] = {
            "iqr_table": iqr_df,
            "adr_cap_val": round(adr_cap_val, 2),
            "n_adr_capped": n_adr_capped,
            "adr_before_mean": round(float(adr_before_treat.mean()), 2),
            "adr_before_std": round(float(adr_before_treat.std()), 2),
            "adr_before_max": round(float(adr_before_treat.max()), 2),
            "adr_after_mean": round(float(df["adr"].mean()), 2),
            "adr_after_std": round(float(df["adr"].std()), 2),
            "adr_after_max": round(float(df["adr"].max()), 2),
        }
        return df

    # ------------------------------------------------------------------
    # Module D: Exploratory Data Analysis (Q19-Q26)
    # ------------------------------------------------------------------
    def _run_module_d(self, df: pd.DataFrame) -> None:
        num_cols = [
            "lead_time", "adr", "stays_in_weekend_nights", "stays_in_week_nights",
            "adults", "children", "previous_cancellations", "booking_changes",
            "days_in_waiting_list", "total_of_special_requests",
        ]
        # Q19: Descriptive statistics
        desc = df[num_cols].describe().T
        desc["median"] = df[num_cols].median()
        desc = desc[["count", "mean", "median", "std", "min", "25%", "50%", "75%", "max"]].round(2)

        # Q25: Skewness and Kurtosis
        skew_kurt = pd.DataFrame(
            {
                "Attribute": num_cols,
                "Skewness": [round(float(df[c].skew()), 3) for c in num_cols],
                "Excess_Kurtosis": [round(float(df[c].kurtosis()), 3) for c in num_cols],
            }
        )

        # Plot 02: Univariate Numerical Histograms (Q20)
        hist_cols = ["lead_time", "adr", "stays_in_week_nights", "total_of_special_requests"]
        fig, axes = plt.subplots(2, 2, figsize=(12, 7.5))
        for ax, col, color in zip(axes.flat, hist_cols, PALETTE[:4]):
            sns.histplot(df[col], bins=35, kde=True, ax=ax, color=color, edgecolor="white", alpha=0.8)
            ax.axvline(df[col].mean(), color="#0F172A", linestyle="--", lw=1.3, label=f"Mean: {df[col].mean():.1f}")
            ax.axvline(df[col].median(), color="#E11D48", linestyle=":", lw=1.5, label=f"Median: {df[col].median():.1f}")
            ax.set_title(f"Distribution of {col}")
            ax.set_xlabel(col)
            ax.set_ylabel("Booking Count")
            ax.legend(fontsize=8)
        fig.suptitle("Q20: Univariate Numerical Distributions (Histograms & KDE)", fontsize=13, fontweight="bold", y=1.01)
        fig.tight_layout()
        self._save_fig(fig, "univariate_hist", "02_univariate_numerical_histograms.png")

        # Plot 03: Univariate Numerical Box Plots (Q20)
        fig, axes = plt.subplots(1, 4, figsize=(13, 4.2))
        for ax, col, color in zip(axes, hist_cols, PALETTE[:4]):
            sns.boxplot(y=df[col], ax=ax, color=color, width=0.45)
            ax.set_title(col)
            ax.set_ylabel("Value")
        fig.suptitle("Q20: Univariate Numerical Spread & Quartiles (Box Plots)", fontsize=13, fontweight="bold", y=1.02)
        fig.tight_layout()
        self._save_fig(fig, "univariate_box", "03_univariate_numerical_boxplots.png")

        # Plot 04: Categorical Frequency Bar Charts (Q21)
        cat_cols = ["hotel", "market_segment", "deposit_type", "customer_type"]
        fig, axes = plt.subplots(2, 2, figsize=(13, 7.8))
        cat_summaries = {}
        for ax, col in zip(axes.flat, cat_cols):
            vc = df[col].value_counts()
            cat_summaries[col] = vc.to_dict()
            bars = ax.barh(vc.index[::-1], vc.values[::-1], color="#1B365D")
            ax.set_title(f"Q21: Frequency of {col}")
            ax.set_xlabel("Bookings")
            ax.set_xlim(0, vc.max() * 1.2)
            for b, v in zip(bars, vc.values[::-1]):
                ax.text(b.get_width() + vc.max() * 0.015, b.get_y() + b.get_height() / 2,
                        f"{v:,} ({v / len(df) * 100:.1f}%)", va="center", fontsize=8)
        fig.tight_layout()
        self._save_fig(fig, "categorical_freq", "04_categorical_frequencies.png")

        # Plot 05: Count Plot (Cancellation by Market Segment)
        fig, ax = plt.subplots(figsize=(11, 4.8))
        order = df["market_segment"].value_counts().index
        sns.countplot(data=df, x="market_segment", hue="is_canceled", order=order, palette=["#0D9488", "#E11D48"], ax=ax)
        ax.set_title("Cancellation Status Count Plot Across Market Segments")
        ax.set_xlabel("Market Segment")
        ax.set_ylabel("Number of Bookings")
        ax.legend(title="is_canceled", labels=["0 (Not Canceled)", "1 (Canceled)"])
        plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
        fig.tight_layout()
        self._save_fig(fig, "count_plot", "05_count_plot_cancellation_by_segment.png")

        # Plot 06: Bivariate Analysis (Q22 - 4 panels + grouped boxplot + scatter)
        fig, axes = plt.subplots(2, 2, figsize=(13, 8.2))
        # Pair 1: Lead Time vs Cancellation (Grouped Box Plot)
        sns.boxplot(data=df, x="is_canceled", y="lead_time", hue="is_canceled", palette=["#0D9488", "#E11D48"], legend=False, ax=axes[0, 0])
        axes[0, 0].set_title("Pair 1: Lead Time vs. Cancellation")
        axes[0, 0].set_xticks([0, 1])
        axes[0, 0].set_xticklabels(["Not Canceled (0)", "Canceled (1)"])
        axes[0, 0].set_ylabel("Lead Time (Days)")

        # Pair 2: Deposit Type vs Cancellation Rate
        dep_rate = df.groupby("deposit_type")["is_canceled"].mean().sort_values(ascending=False) * 100
        dep_bars = axes[0, 1].bar(dep_rate.index, dep_rate.values, color=["#E11D48", "#D97706", "#0D9488"])
        axes[0, 1].set_title("Pair 2: Deposit Type vs. Cancellation Rate (%)")
        axes[0, 1].set_ylabel("Cancellation Rate (%)")
        axes[0, 1].set_ylim(0, 110)
        for b, v in zip(dep_bars, dep_rate.values):
            axes[0, 1].text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{v:.1f}%", ha="center", fontsize=9, fontweight="bold")

        # Pair 3: Special Requests vs Cancellation Rate
        req_rate = df.groupby("total_of_special_requests")["is_canceled"].mean() * 100
        axes[1, 0].plot(req_rate.index, req_rate.values, marker="o", lw=2.2, color="#2563EB")
        axes[1, 0].fill_between(req_rate.index, req_rate.values, alpha=0.15, color="#2563EB")
        axes[1, 0].set_title("Pair 3: Special Requests vs. Cancellation Rate")
        axes[1, 0].set_xlabel("Total Special Requests")
        axes[1, 0].set_ylabel("Cancellation Rate (%)")

        # Pair 4: Scatter Plot (Lead Time vs ADR colored by Hotel, sampled for legibility)
        samp = df.sample(n=min(4000, len(df)), random_state=42)
        sns.scatterplot(data=samp, x="lead_time", y="adr", hue="hotel", alpha=0.45, s=18, palette=["#1B365D", "#D97706"], ax=axes[1, 1])
        axes[1, 1].set_title("Pair 4: Lead Time vs. ADR by Hotel Type (Sample n=4,000)")
        axes[1, 1].set_xlabel("Lead Time (Days)")
        axes[1, 1].set_ylabel("ADR (EUR)")
        fig.tight_layout()
        self._save_fig(fig, "bivariate", "06_bivariate_relationships.png")

        # Plot 07: Correlation Matrix & Heatmap (Q23)
        corr_cols = [
            "is_canceled", "lead_time", "adr", "stays_in_weekend_nights", "stays_in_week_nights",
            "adults", "children", "is_repeated_guest", "previous_cancellations",
            "booking_changes", "required_car_parking_spaces", "total_of_special_requests",
        ]
        corr_mat = df[corr_cols].corr()
        fig, ax = plt.subplots(figsize=(10.5, 8.2))
        mask = np.triu(np.ones_like(corr_mat, dtype=bool))
        sns.heatmap(corr_mat, mask=mask, annot=True, fmt=".2f", cmap="RdBu_r", center=0, linewidths=0.5, ax=ax, annot_kws={"size": 8})
        ax.set_title("Q23: Pearson Correlation Heatmap (Cleaned Numerical & Target Features)")
        fig.tight_layout()
        self._save_fig(fig, "correlation_heatmap", "07_correlation_heatmap.png")

        # Plot 08: Multivariate Analysis (Q24 - Monthly ADR by Hotel & Cancellation + Segment x Deposit Heatmap)
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.8))
        df_m = df.copy()
        df_m["month_num"] = df_m["arrival_date_month"].map(self.MONTH_TO_NUM)
        monthly = df_m.groupby(["month_num", "hotel"])["adr"].mean().unstack()
        monthly.index = [self.MONTH_ORDER[i - 1][:3] for i in monthly.index]
        monthly.plot(marker="o", lw=2.2, ax=ax1, color=["#1B365D", "#0D9488"])
        ax1.set_title("Q24: Seasonal Mean ADR by Month & Hotel Type")
        ax1.set_xlabel("Arrival Month")
        ax1.set_ylabel("Mean ADR (EUR)")
        ax1.grid(alpha=0.25)

        pivot_cancel = df.pivot_table(index="market_segment", columns="hotel", values="is_canceled", aggfunc="mean") * 100
        sns.heatmap(pivot_cancel, annot=True, fmt=".1f", cmap="YlOrRd", ax=ax2, linewidths=0.5)
        ax2.set_title("Q24: Cancellation Rate (%) by Market Segment x Hotel")
        ax2.set_xlabel("Hotel Type")
        ax2.set_ylabel("Market Segment")
        fig.tight_layout()
        self._save_fig(fig, "multivariate", "08_multivariate_facet_analysis.png")

        # Pair 5 stats: hotel vs adr
        hotel_adr = df.groupby("hotel")["adr"].agg(["count", "mean", "median", "std"]).round(2)
        cancel_lead = df.groupby("is_canceled")["lead_time"].agg(["mean", "median", "std"]).round(2)

        self.results["module_d"] = {
            "descriptive_stats": desc,
            "skew_kurt": skew_kurt,
            "categorical_summaries": cat_summaries,
            "deposit_cancel_rates": dep_rate.round(2).to_dict(),
            "special_req_cancel_rates": req_rate.round(2).to_dict(),
            "hotel_adr_summary": hotel_adr,
            "cancel_lead_summary": cancel_lead,
            "corr_with_target": corr_mat["is_canceled"].drop("is_canceled").sort_values().round(3).to_dict(),
            "corr_matrix": corr_mat.round(3),
        }

    # ------------------------------------------------------------------
    # Module F & G: Feature Engineering, Selection & Baseline ML (Q31-Q42)
    # ------------------------------------------------------------------
    def _run_module_f_g(self, df: pd.DataFrame) -> None:
        fe = df.copy()

        # Q31 & Q32: Feature Engineering (Date extraction, ratios, combinations, aggregations)
        fe["arrival_month_num"] = fe["arrival_date_month"].map(self.MONTH_TO_NUM)
        fe["arrival_date"] = pd.to_datetime(
            dict(year=fe["arrival_date_year"], month=fe["arrival_month_num"], day=fe["arrival_date_day_of_month"]),
            errors="coerce",
        )
        fe["arrival_day_of_week"] = fe["arrival_date"].dt.dayofweek
        fe["arrival_quarter"] = fe["arrival_date"].dt.quarter
        fe["is_weekend_arrival"] = fe["arrival_day_of_week"].isin([4, 5, 6]).astype(int)

        # Combinations & Ratios
        fe["total_nights"] = fe["stays_in_weekend_nights"] + fe["stays_in_week_nights"]
        fe["total_guests"] = fe["adults"] + fe["children"] + fe["babies"]
        fe["estimated_total_revenue"] = fe["adr"] * fe["total_nights"]
        fe["weekend_night_ratio"] = np.where(fe["total_nights"] > 0, fe["stays_in_weekend_nights"] / fe["total_nights"], 0.0)
        fe["room_type_mismatch"] = (fe["reserved_room_type"] != fe["assigned_room_type"]).astype(int)
        fe["prior_cancel_ratio"] = np.where(
            (fe["previous_cancellations"] + fe["previous_bookings_not_canceled"]) > 0,
            fe["previous_cancellations"] / (fe["previous_cancellations"] + fe["previous_bookings_not_canceled"]),
            0.0,
        )
        fe["special_requests_per_guest"] = np.where(fe["total_guests"] > 0, fe["total_of_special_requests"] / fe["total_guests"], 0.0)

        engineered_cols = [
            "arrival_month_num", "arrival_day_of_week", "arrival_quarter", "is_weekend_arrival",
            "total_nights", "total_guests", "estimated_total_revenue",
            "weekend_night_ratio", "room_type_mismatch", "prior_cancel_ratio", "special_requests_per_guest",
        ]

        # Q33: Check highly correlated / redundant features among numeric columns
        num_fe_cols = list(fe.select_dtypes(include=[np.number]).columns)
        num_fe_cols = [c for c in num_fe_cols if c != "is_canceled"]
        corr_fe = fe[num_fe_cols].corr().abs()
        high_corr_pairs = []
        cols_list = corr_fe.columns
        for i in range(len(cols_list)):
            for j in range(i + 1, len(cols_list)):
                val = float(corr_fe.iloc[i, j])
                if val >= 0.75:
                    high_corr_pairs.append({"Feature_A": cols_list[i], "Feature_B": cols_list[j], "Abs_Corr": round(val, 3)})
        high_corr_df = pd.DataFrame(high_corr_pairs)

        # Q37 & Q42: Drop Data Leakage fields BEFORE splitting!
        # 'reservation_status' and 'reservation_status_date' directly encode the final outcome post-hoc.
        # Drop raw 'arrival_date' (already decomposed into numeric calendar features), and high-cardinality 'country' / 'agent'
        # replaced by top-N or encoded safely inside pipeline.
        top_countries = fe["country"].value_counts().nlargest(12).index
        fe["country_grouped"] = np.where(fe["country"].isin(top_countries), fe["country"], "Other")

        leakage_cols = ["reservation_status", "reservation_status_date"]
        drop_cols = leakage_cols + [
            "is_canceled", "arrival_date", "arrival_date_month", "country",
            "agent", "arrival_date_week_number",  # redundant with arrival_month_num & quarter
        ]

        X = fe.drop(columns=drop_cols)
        y = fe["is_canceled"].astype(int)

        # Q38: Stratified 80/20 Train-Test Split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.20, random_state=42, stratify=y
        )

        # Q34: Feature Selection on TRAINING SET ONLY (prevents data leakage!)
        numeric_features = [c for c in X_train.columns if pd.api.types.is_numeric_dtype(X_train[c])]
        categorical_features = [c for c in X_train.columns if c not in numeric_features]

        mi_scores = mutual_info_classif(X_train[numeric_features].fillna(0), y_train, random_state=42)
        skb = SelectKBest(score_func=f_classif, k="all").fit(X_train[numeric_features].fillna(0), y_train)
        fs_df = pd.DataFrame(
            {
                "Feature": numeric_features,
                "Mutual_Info": np.round(mi_scores, 4),
                "ANOVA_F": np.round(skb.scores_, 2),
            }
        ).sort_values("Mutual_Info", ascending=False).reset_index(drop=True)

        # Plot 11: Feature Selection (Mutual Information Top 15)
        top15_mi = fs_df.head(15).iloc[::-1]
        fig, ax = plt.subplots(figsize=(10.5, 5.5))
        bars = ax.barh(top15_mi["Feature"], top15_mi["Mutual_Info"], color="#2563EB")
        ax.set_title("Q34: Top 15 Numerical & Engineered Features by Mutual Information (Train Fold)")
        ax.set_xlabel("Mutual Information Score with Target (is_canceled)")
        ax.set_xlim(0, top15_mi["Mutual_Info"].max() * 1.18)
        for b, v in zip(bars, top15_mi["Mutual_Info"]):
            ax.text(b.get_width() + 0.0015, b.get_y() + b.get_height() / 2, f"{v:.4f}", va="center", fontsize=8.5)
        fig.tight_layout()
        self._save_fig(fig, "feature_selection", "11_feature_importance_selection.png")

        # Q39, Q40, Q42: Leakage-Safe ColumnTransformer + Pipelines (fit ONLY on X_train!)
        preprocessor = ColumnTransformer(
            transformers=[
                ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), numeric_features),
                ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical_features),
            ]
        )

        models = {
            "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
            "Decision Tree (max_depth=8)": DecisionTreeClassifier(max_depth=8, random_state=42),
            "Random Forest (n=100)": RandomForestClassifier(n_estimators=100, max_depth=14, random_state=42, n_jobs=-1),
        }

        eval_rows = []
        roc_data = {}
        cms = {}
        best_rf_pipe = None

        for name, clf in models.items():
            pipe = Pipeline([("prep", preprocessor), ("clf", clf)])
            pipe.fit(X_train, y_train)
            y_pred = pipe.predict(X_test)
            y_prob = pipe.predict_proba(X_test)[:, 1]
            eval_rows.append(
                {
                    "Model": name,
                    "Accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
                    "Precision": round(float(precision_score(y_test, y_pred)), 4),
                    "Recall": round(float(recall_score(y_test, y_pred)), 4),
                    "F1_Score": round(float(f1_score(y_test, y_pred)), 4),
                    "ROC_AUC": round(float(roc_auc_score(y_test, y_prob)), 4),
                }
            )
            fpr, tpr, _ = roc_curve(y_test, y_prob)
            roc_data[name] = (fpr, tpr, roc_auc_score(y_test, y_prob))
            cms[name] = confusion_matrix(y_test, y_pred)
            if "Random Forest" in name:
                best_rf_pipe = pipe

        eval_df = pd.DataFrame(eval_rows)

        # Plot 12: Confusion Matrix (Best Baseline) & Multi-Model ROC Curve
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))
        best_cm = cms["Random Forest (n=100)"]
        sns.heatmap(
            best_cm, annot=True, fmt=",d", cmap="Blues", cbar=False, ax=ax1,
            xticklabels=["Pred: Not Canceled (0)", "Pred: Canceled (1)"],
            yticklabels=["True: Not Canceled (0)", "True: Canceled (1)"],
            annot_kws={"size": 11, "weight": "bold"},
        )
        ax1.set_title("Q40: Confusion Matrix (Random Forest Baseline)")

        for (name, (fpr, tpr, auc_val)), col in zip(roc_data.items(), ["#1B365D", "#D97706", "#0D9488"]):
            ax2.plot(fpr, tpr, lw=2.2, color=col, label=f"{name} (AUC = {auc_val:.4f})")
        ax2.plot([0, 1], [0, 1], "k--", lw=1.2, alpha=0.6, label="Random Chance (AUC = 0.50)")
        ax2.set_title("Q40: ROC-AUC Evaluation Across Baseline Models")
        ax2.set_xlabel("False Positive Rate")
        ax2.set_ylabel("True Positive Rate")
        ax2.legend(loc="lower right", fontsize=8.5)
        ax2.grid(alpha=0.25)
        fig.tight_layout()
        self._save_fig(fig, "model_evaluation", "12_baseline_model_confusion_roc.png")

        self.results["module_f"] = {
            "engineered_features": engineered_cols,
            "high_corr_pairs": high_corr_df,
            "feature_selection_top15": fs_df.head(15),
        }
        self.results["module_g"] = {
            "X_shape": X.shape,
            "train_shape": X_train.shape,
            "test_shape": X_test.shape,
            "train_pos_rate": round(float(y_train.mean() * 100), 2),
            "test_pos_rate": round(float(y_test.mean() * 100), 2),
            "leakage_cols_removed": leakage_cols,
            "eval_table": eval_df,
            "best_cm": best_cm.tolist(),
        }

    # ------------------------------------------------------------------
    # Module H: Environment & Reproducibility Summary
    # ------------------------------------------------------------------
    def _collect_environment(self) -> None:
        import sklearn
        import scipy
        self.results["module_h"] = {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "pandas_version": pd.__version__,
            "numpy_version": np.__version__,
            "matplotlib_version": matplotlib.__version__,
            "seaborn_version": sns.__version__,
            "sklearn_version": sklearn.__version__,
            "scipy_version": scipy.__version__,
        }

    def run_all(self) -> Dict[str, Any]:
        """Executes Modules A-H in sequence and returns full structured results."""
        logger.info("Executing Module H Workflow Diagram & Environment Check...")
        self._plot_workflow_diagram()
        self._collect_environment()

        logger.info("Executing Modules A & B (Understanding & Data Quality Audit)...")
        self._run_module_a_b()

        logger.info("Executing Modules C & E (Cleaning, Preprocessing & Outlier Treatment)...")
        df_clean = self._run_module_c_e()

        logger.info("Executing Module D (Exploratory Data Analysis)...")
        self._run_module_d(df_clean)

        logger.info("Executing Modules F & G (Feature Engineering, Selection & Baseline ML)...")
        self._run_module_f_g(df_clean)

        self.results["figures"] = dict(self.figures)
        logger.info(f"Completed full EDA pipeline with {len(self.figures)} visualizations.")
        return self.results
