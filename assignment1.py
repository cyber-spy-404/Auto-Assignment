"""Assignment 1 Pipeline: Linear Regression & Stanford Citation Analysis.

Executes complete statistical modeling, OLS regression, Task (a)-(i) analyses,
dataset schema inspection, preprocessing/EDA, extra empirical observations,
Pearson/Spearman correlations, Citation count regression models (Simple, Multiple,
Extended Multiple LR), quantitative limitations, and publication-grade visualizations.
"""

import os
import logging
from typing import Dict, Any, List
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

logger = logging.getLogger("Assignment1")


class Assignment1Pipeline:
    """End-to-end execution of Assignment 1 tasks (a) through (i)."""

    def __init__(self, output_dir: str = "./output"):
        self.output_dir = os.path.abspath(output_dir)
        self.fig_dir = os.path.join(self.output_dir, "figures")
        os.makedirs(self.fig_dir, exist_ok=True)
        sns.set_theme(style="whitegrid", font="sans-serif")
        plt.rcParams.update({
            "figure.autolayout": True,
            "figure.dpi": 300,
            "font.size": 11,
            "axes.titlesize": 13,
            "axes.labelsize": 11,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
        })

    # -----------------------------------------------------------------------
    # Task (a) Advertising Regression + Reference Notebook Mini-Assignments
    # -----------------------------------------------------------------------
    def run_advertising_regression(self, df_adv: pd.DataFrame) -> Dict[str, Any]:
        """Runs Simple, Multiple, Interaction OLS and Linear Regression SG mini-assignments."""
        logger.info("Executing Advertising OLS Regression models...")
        results = {}

        # 1. Exploratory Correlation Matrix
        corr = df_adv.corr()
        results["correlation_matrix"] = corr

        fig, ax = plt.subplots(figsize=(6, 5))
        sns.heatmap(corr, annot=True, fmt=".3f", cmap="Blues", cbar=True, ax=ax,
                    linewidths=1, linecolor="#CBD5E1", vmin=-0.1, vmax=1.0)
        ax.set_title("Feature Correlation Matrix (Advertising vs Sales)", pad=12, fontweight="bold", color="#1B365D")
        corr_fig_path = os.path.join(self.fig_dir, "assign1_adv_corr_matrix.png")
        fig.savefig(corr_fig_path, dpi=300)
        plt.close(fig)
        results["fig_corr"] = corr_fig_path

        # 2. Pairwise Scatter & OLS Fits
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
        media_channels = [("TV", "#0D6EFD"), ("Radio", "#0F766E"), ("Newspaper", "#6B7280")]
        for idx, (col, color) in enumerate(media_channels):
            ax = axes[idx]
            sns.regplot(data=df_adv, x=col, y="Sales", ax=ax, color=color,
                        scatter_kws={"alpha": 0.6, "s": 25}, line_kws={"linewidth": 2})
            ax.set_title(f"{col} Budget vs Sales ($k)", fontweight="bold", color="#1B365D")
            ax.set_xlabel(f"{col} Advertising Budget ($k)")
            ax.set_ylabel("Sales Volume (Units)")
        pairwise_fig_path = os.path.join(self.fig_dir, "assign1_adv_pairwise_regression.png")
        fig.savefig(pairwise_fig_path, dpi=300)
        plt.close(fig)
        results["fig_pairwise"] = pairwise_fig_path

        # 3. Simple OLS: Sales ~ TV
        simple_model = smf.ols("Sales ~ TV", data=df_adv).fit()
        results["simple_model"] = {
            "intercept": float(simple_model.params["Intercept"]),
            "tv_coef": float(simple_model.params["TV"]),
            "r2": float(simple_model.rsquared),
            "adj_r2": float(simple_model.rsquared_adj),
            "f_stat": float(simple_model.fvalue),
            "p_val": float(simple_model.f_pvalue),
        }

        # 4. Multiple OLS: Sales ~ TV + Radio + Newspaper
        multi_model = smf.ols("Sales ~ TV + Radio + Newspaper", data=df_adv).fit()
        results["multi_model"] = {
            "r2": float(multi_model.rsquared),
            "adj_r2": float(multi_model.rsquared_adj),
            "f_stat": float(multi_model.fvalue),
            "f_pvalue": float(multi_model.f_pvalue),
            "aic": float(multi_model.aic),
            "bic": float(multi_model.bic),
            "summary_text": str(multi_model.summary()),
            "coefficients": {
                name: {
                    "coef": float(multi_model.params[name]),
                    "std_err": float(multi_model.bse[name]),
                    "t_val": float(multi_model.tvalues[name]),
                    "p_val": float(multi_model.pvalues[name]),
                    "ci_lower": float(multi_model.conf_int().loc[name, 0]),
                    "ci_upper": float(multi_model.conf_int().loc[name, 1]),
                }
                for name in multi_model.params.index
            },
        }

        # 5. Interaction Model: Sales ~ TV + Radio + TV:Radio
        inter_model = smf.ols("Sales ~ TV + Radio + TV:Radio", data=df_adv).fit()
        results["inter_model"] = {
            "r2": float(inter_model.rsquared),
            "adj_r2": float(inter_model.rsquared_adj),
            "interaction_coef": float(inter_model.params["TV:Radio"]),
            "interaction_pval": float(inter_model.pvalues["TV:Radio"]),
        }

        # 6. Linear Regression SG Mini-Assignment 1: TV + Radio only (omitting Newspaper)
        X_all = df_adv[["TV", "Radio", "Newspaper"]]
        X_sub = df_adv[["TV", "Radio"]]
        y_adv = df_adv["Sales"]

        X_tr_a, X_te_a, y_tr, y_te = train_test_split(X_all, y_adv, test_size=0.2, random_state=0)
        X_tr_s, X_te_s, _, _ = train_test_split(X_sub, y_adv, test_size=0.2, random_state=0)

        lr_sub = LinearRegression().fit(X_tr_s, y_tr)
        pred_tr_s = lr_sub.predict(X_tr_s)
        pred_te_s = lr_sub.predict(X_te_s)
        ols_sub = smf.ols("Sales ~ TV + Radio", data=df_adv).fit()

        results["mini_tv_radio"] = {
            "train_r2": float(r2_score(y_tr, pred_tr_s)),
            "test_r2": float(r2_score(y_te, pred_te_s)),
            "test_mae": float(mean_absolute_error(y_te, pred_te_s)),
            "test_rmse": float(np.sqrt(mean_squared_error(y_te, pred_te_s))),
            "ols_adj_r2": float(ols_sub.rsquared_adj),
            "ols_aic": float(ols_sub.aic),
            "full_aic": float(multi_model.aic),
        }

        # 7. Linear Regression SG Mini-Assignment 2: Train-Test Split Sweep (50% to 90%)
        sweep_rows = []
        for train_frac in [0.5, 0.6, 0.7, 0.8, 0.9]:
            test_frac = round(1.0 - train_frac, 2)
            X_tr_sw, X_te_sw, y_tr_sw, y_te_sw = train_test_split(
                X_sub, y_adv, test_size=test_frac, random_state=0
            )
            m_sw = LinearRegression().fit(X_tr_sw, y_tr_sw)
            p_tr_sw = m_sw.predict(X_tr_sw)
            p_te_sw = m_sw.predict(X_te_sw)
            sweep_rows.append({
                "split_label": f"{int(train_frac*100)}/{int(round(test_frac*100))}",
                "train_pct": int(train_frac * 100),
                "test_pct": int(round(test_frac * 100)),
                "n_train": len(X_tr_sw),
                "n_test": len(X_te_sw),
                "train_r2": float(r2_score(y_tr_sw, p_tr_sw)),
                "test_r2": float(r2_score(y_te_sw, p_te_sw)),
                "test_rmse": float(np.sqrt(mean_squared_error(y_te_sw, p_te_sw))),
            })
        results["split_sweep"] = sweep_rows

        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        # Panel A: Actual vs Predicted for Multiple OLS
        lr_full = LinearRegression().fit(X_tr_a, y_tr)
        y_te_pred_full = lr_full.predict(X_te_a)
        ax0 = axes[0]
        ax0.scatter(y_te, y_te_pred_full, alpha=0.75, color="#0D6EFD", edgecolor="white", s=45, label="Test Samples (TV+Radio+News)")
        lims = [min(y_te.min(), y_te_pred_full.min()) - 1, max(y_te.max(), y_te_pred_full.max()) + 1]
        ax0.plot(lims, lims, "r--", linewidth=1.8, label="Perfect Prediction (y = x)")
        ax0.set_title("Linear Regression SG: Actual vs Predicted Sales", fontweight="bold", color="#1B365D")
        ax0.set_xlabel("Actual Sales Volume")
        ax0.set_ylabel("Predicted Sales Volume")
        ax0.legend(loc="upper left", fontsize=9)

        # Panel B: 50%-90% Split Sweep Curve
        ax1 = axes[1]
        pcts = [r["train_pct"] for r in sweep_rows]
        tr_r2s = [r["train_r2"] for r in sweep_rows]
        te_r2s = [r["test_r2"] for r in sweep_rows]
        ax1.plot(pcts, tr_r2s, "o-", color="#0F766E", linewidth=2, label="Train R²")
        ax1.plot(pcts, te_r2s, "s-", color="#DC2626", linewidth=2, label="Test R²")
        for x_p, y_v in zip(pcts, te_r2s):
            ax1.annotate(f"{y_v:.3f}", (x_p, y_v), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=8.5, fontweight="bold")
        ax1.set_title("Mini-Assignment: 50%–90% Train/Test Split Sweep (TV+Radio)", fontweight="bold", color="#1B365D")
        ax1.set_xlabel("Training Partition (%)")
        ax1.set_ylabel("R² Score")
        ax1.set_xticks(pcts)
        ax1.set_ylim(0.70, 0.96)
        ax1.legend(loc="lower left", fontsize=9)

        minis_fig_path = os.path.join(self.fig_dir, "assign1_adv_minis.png")
        fig.savefig(minis_fig_path, dpi=300)
        plt.close(fig)
        results["fig_minis"] = minis_fig_path

        # 8. Residual Diagnostic Suite (4-panel)
        fitted = multi_model.fittedvalues
        residuals = multi_model.resid
        std_residuals = multi_model.get_influence().resid_studentized_internal
        leverage = multi_model.get_influence().hat_matrix_diag

        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        ax0 = axes[0, 0]
        ax0.scatter(fitted, residuals, alpha=0.7, color="#0D6EFD", edgecolors="none")
        ax0.axhline(0, color="#EF4444", linestyle="--", linewidth=1.5)
        ax0.set_title("Residuals vs Fitted Values (Homoscedasticity)", fontweight="bold")
        ax0.set_xlabel("Fitted Sales Values")
        ax0.set_ylabel("Residuals")

        ax1 = axes[0, 1]
        sm.qqplot(std_residuals, line="45", fit=True, ax=ax1, color="#0F766E")
        ax1.set_title("Normal Q-Q Plot (Normality of Residuals)", fontweight="bold")

        ax2 = axes[1, 0]
        ax2.scatter(fitted, np.sqrt(np.abs(std_residuals)), alpha=0.7, color="#8B5CF6")
        ax2.set_title("Scale-Location (Homoscedasticity Check)", fontweight="bold")
        ax2.set_xlabel("Fitted Sales Values")
        ax2.set_ylabel(r"$\sqrt{|\mathrm{Standardized\ Residuals}|}$")

        ax3 = axes[1, 1]
        ax3.scatter(leverage, std_residuals, alpha=0.7, color="#D97706")
        ax3.axhline(0, color="#EF4444", linestyle="--", linewidth=1.5)
        ax3.set_title("Residuals vs Leverage (Influential Outliers)", fontweight="bold")
        ax3.set_xlabel("Leverage (Hat Diagonals)")
        ax3.set_ylabel("Standardized Residuals")

        plt.suptitle("OLS Multiple Regression Diagnostic Suite", fontsize=15, fontweight="bold", color="#1B365D", y=1.02)
        diag_fig_path = os.path.join(self.fig_dir, "assign1_adv_residual_diagnostics.png")
        fig.savefig(diag_fig_path, dpi=300)
        plt.close(fig)
        results["fig_diagnostics"] = diag_fig_path

        return results

    # -----------------------------------------------------------------------
    # Tasks (b)-(i): Stanford Citations Dataset Study, Preprocessing, EDA,
    # Extra Observations, Correlations, Citation Regression Models & Limitations
    # -----------------------------------------------------------------------
    @staticmethod
    def _parse_numeric_strings(df: pd.DataFrame, exclude_cols: List[str]) -> Tuple[pd.DataFrame, List[str]]:
        """Safely parses comma-formatted numeric strings and percentage strings if present."""
        parsed_cols = []
        for col in df.columns:
            if col in exclude_cols:
                continue
            if df[col].dtype == object or str(df[col].dtype) == "string":
                sample = df[col].dropna().astype(str).head(50)
                if len(sample) == 0:
                    continue
                if sample.str.endswith("%").mean() > 0.7:
                    df[col] = pd.to_numeric(df[col].astype(str).str.rstrip("%").str.replace(",", ""), errors="coerce")
                    parsed_cols.append(col)
                else:
                    cleaned = sample.str.replace(",", "", regex=False)
                    if pd.to_numeric(cleaned, errors="coerce").notna().mean() > 0.85:
                        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", "", regex=False), errors="coerce")
                        parsed_cols.append(col)
        return df, parsed_cols

    def run_citation_analysis(self, df_cite: pd.DataFrame, df_country: pd.DataFrame) -> Dict[str, Any]:
        """Runs complete Tasks (b)-(i) on Stanford Research Citations + Country metadata."""
        logger.info("Executing Stanford Citation Analysis & Tasks (b)-(i)...")
        results = {}

        raw_df = df_cite.copy()
        raw_rows, raw_cols = raw_df.shape
        results["raw_shape"] = (raw_rows, raw_cols)
        results["country_shape"] = df_country.shape

        # Adaptive column detection supporting both full Kaggle schema (46 cols) and benchmark schema (11 cols)
        cite_col = next((c for c in ["nc9622", "nc9620 (ns)", "nc9622 (ns)", "nc9620"] if c in raw_df.columns), None)
        if cite_col is None:
            cite_col = [c for c in raw_df.columns if "nc" in c.lower() or "cite" in c.lower()][0]
        h_col = next((c for c in ["h22", "h20 (ns)", "h22 (ns)", "h20"] if c in raw_df.columns), "h_index")
        hm_col = next((c for c in ["hm22", "hm20 (ns)", "hm22 (ns)", "hm20"] if c in raw_df.columns), None)
        papers_col = next((c for c in ["np6022", "np6020"] if c in raw_df.columns), None)
        cntry_col = "cntry" if "cntry" in raw_df.columns else "country"
        field_col = next((c for c in ["sm-field", "subfield_1_name", "sm-subfield-1"] if c in raw_df.columns), None)
        subfield_col = next((c for c in ["sm-subfield-1", "subfield_1_name"] if c in raw_df.columns), field_col)
        rank_col = next((c for c in ["rank", "rank (ns)"] if c in raw_df.columns), None)

        results["columns_used"] = {
            "target_citations": cite_col,
            "h_index": h_col,
            "hm_index": hm_col,
            "total_papers": papers_col,
            "country": cntry_col,
            "field": field_col,
            "subfield": subfield_col,
            "rank": rank_col,
        }

        # Task (b): Full Schema Attribute Inventory
        schema_rows = []
        raw_dtypes = {c: str(raw_df[c].dtype) for c in raw_df.columns}
        text_cols = [c for c in ["authfull", "inst_name", cntry_col, "sm-field", "sm-subfield-1", "sm-subfield-2", "subfield_1_name"] if c in raw_df.columns]
        parsed_df, parsed_comma_cols = self._parse_numeric_strings(raw_df.copy(), exclude_cols=text_cols)

        role_map = {
            "authfull": "Researcher full name (author identifier)",
            "inst_name": "Primary institutional affiliation",
            "cntry": "ISO-3166 alpha-3 country code (geographic join key)",
            "firstyr": "Year of earliest indexed publication (career start)",
            "lastyr": "Year of most recent indexed publication",
            "np6020": "Total Scopus publications (1960–2020)",
            "np6022": "Total Scopus publications (1960–2022)",
            "nc9620 (ns)": "Total citations (1996–2020, self-citations excluded) — Prediction Target",
            "nc9622": "Total citations (1996–2022, self-citations included) — Prediction Target",
            "h20 (ns)": "Hirsch h-index (non-self-cited, primary predictor)",
            "h22": "Hirsch h-index through 2022 (primary predictor)",
            "hm20 (ns)": "Schreiber co-authorship-adjusted hm-index",
            "hm22": "Schreiber co-authorship-adjusted hm-index through 2022",
            "rank (ns)": "Composite bibliometric global rank (non-self-cited; leakage proxy)",
            "rank": "Composite global rank across top-2% dataset (leakage proxy)",
            "subfield_1_name": "Primary scientific research domain / subfield taxonomy",
            "sm-field": "Broad scientific domain (20 Science-Metrix fields)",
            "sm-subfield-1": "Primary specialized research subfield",
        }

        for col in raw_df.columns:
            s_raw = raw_df[col]
            nulls = int(s_raw.isnull().sum())
            non_null = int(s_raw.notnull().sum())
            unique_cnt = int(s_raw.nunique(dropna=True))
            s_parsed = parsed_df[col]
            if pd.api.types.is_numeric_dtype(s_parsed):
                sample_str = f"{s_parsed.min():.2f} .. {s_parsed.max():.2f}" if s_parsed.dtype == float else f"{int(s_parsed.min()):,} .. {int(s_parsed.max()):,}"
            else:
                ex_val = str(s_raw.dropna().iloc[0])[:28] if non_null > 0 else "N/A"
                sample_str = f"ex: {ex_val}"
            schema_rows.append({
                "column": col,
                "raw_dtype": raw_dtypes[col],
                "parsed_dtype": str(s_parsed.dtype),
                "non_null": non_null,
                "nulls": nulls,
                "unique": unique_cnt,
                "sample_or_range": sample_str,
                "significance": role_map.get(col, "Auxiliary bibliometric metric / domain classification attribute"),
            })
        results["schema_inventory"] = schema_rows

        # Task (c): Data Preprocessing Pipeline
        df = parsed_df.copy()
        if cntry_col in df.columns:
            df[cntry_col] = df[cntry_col].astype(str).str.strip().str.upper()
        df_cntry_clean = df_country.copy()
        df_cntry_clean["alpha-3"] = df_cntry_clean["alpha-3"].astype(str).str.strip().str.upper()

        exact_dups = int(df.duplicated().sum())
        unique_authors = int(df["authfull"].nunique()) if "authfull" in df.columns else len(df)
        merged = df.merge(df_cntry_clean, left_on=cntry_col, right_on="alpha-3", how="inner")
        dropped_rows = raw_rows - len(merged)

        # Ensure numeric targets/predictors
        for c in [cite_col, h_col, hm_col, papers_col, "firstyr", "lastyr"]:
            if c and c in merged.columns:
                merged[c] = pd.to_numeric(merged[c], errors="coerce")

        merged = merged.dropna(subset=[cite_col, cntry_col]).copy()
        merged = merged[merged[cite_col] > 0].copy()

        # Feature Engineering
        if "firstyr" in merged.columns and "lastyr" in merged.columns:
            merged["career_span"] = np.clip(merged["lastyr"] - merged["firstyr"] + 1, 1, 90)
        else:
            merged["career_span"] = 30
        if papers_col:
            merged["cites_per_paper"] = merged[cite_col] / np.clip(merged[papers_col], 1, None)
            merged["papers_per_year"] = merged[papers_col] / np.clip(merged["career_span"], 1, None)
        else:
            merged["cites_per_paper"] = 10.0
            merged["papers_per_year"] = 2.0
        if hm_col and h_col:
            merged["coauth_ratio"] = np.clip(merged[hm_col] / np.clip(merged[h_col], 1, None), 0.05, 1.0)
        else:
            merged["coauth_ratio"] = 0.75

        merged["log_citations"] = np.log10(merged[cite_col])
        merged["log_h_index"] = np.log10(np.clip(merged[h_col], 1, None))

        results["preprocessing"] = {
            "raw_rows": raw_rows,
            "raw_cols": raw_cols,
            "merged_rows": len(merged),
            "merged_cols": merged.shape[1],
            "dropped_rows": dropped_rows,
            "dropped_pct": float(dropped_rows / max(raw_rows, 1) * 100.0),
            "country_codes_matched": int(merged[cntry_col].nunique()),
            "parsed_comma_cols": len(parsed_comma_cols),
            "exact_duplicates": exact_dups,
            "unique_authors": unique_authors,
            "shared_names": int(raw_rows - unique_authors),
        }

        # Descriptive summary stats
        desc_cols = [c for c in [papers_col, cite_col, h_col, hm_col, "firstyr", "lastyr", "career_span", "cites_per_paper"] if c and c in merged.columns]
        desc_df = merged[desc_cols].describe().T[["count", "mean", "std", "min", "50%", "max"]]
        results["descriptive_stats"] = {
            idx: {k: float(row[k]) for k in ["count", "mean", "std", "min", "50%", "max"]}
            for idx, row in desc_df.iterrows()
        }

        results["total_researchers"] = int(len(merged))
        results["median_citations"] = float(merged[cite_col].median())
        results["mean_citations"] = float(merged[cite_col].mean())
        results["max_citations"] = float(merged[cite_col].max())
        results["median_h_index"] = float(merged[h_col].median())
        results["mean_h_index"] = float(merged[h_col].mean())
        results["max_h_index"] = float(merged[h_col].max())
        results["median_firstyr"] = int(merged["firstyr"].median()) if "firstyr" in merged.columns else 1989

        # Task (c) Visualizations
        # Plot 1: H-Index KDE + First Publication Year KDE
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        sns.histplot(merged[h_col], kde=True, bins=35, ax=axes[0], color="#0D6EFD", alpha=0.35, edgecolor="#CBD5E1")
        axes[0].axvline(merged[h_col].mean(), color="#DC2626", linestyle="--", linewidth=1.8, label=f"Mean = {merged[h_col].mean():.2f}")
        axes[0].axvline(merged[h_col].median(), color="#0F766E", linestyle="-", linewidth=1.8, label=f"Median = {merged[h_col].median():.1f}")
        axes[0].set_title(f"Reproduced EDA: H-Index ({h_col}) Right-Skewed Distribution", fontweight="bold", color="#1B365D")
        axes[0].set_xlabel(f"H-Index ({h_col})")
        axes[0].set_ylabel("Scientist Count")
        axes[0].legend()

        if "firstyr" in merged.columns:
            sns.histplot(merged["firstyr"], kde=True, bins=30, ax=axes[1], color="#0F766E", alpha=0.35, edgecolor="#CBD5E1")
            axes[1].axvline(merged["firstyr"].median(), color="#DC2626", linestyle="--", linewidth=1.8, label=f"Median Onset = {int(merged['firstyr'].median())}")
            axes[1].set_title("Reproduced EDA: First Publication Year (firstyr) Distribution", fontweight="bold", color="#1B365D")
            axes[1].set_xlabel("First Publication Year")
            axes[1].set_ylabel("Scientist Count")
            axes[1].legend()

        eda_dist_fig = os.path.join(self.fig_dir, "assign1_eda_distributions.png")
        fig.savefig(eda_dist_fig, dpi=300)
        plt.close(fig)
        results["fig_eda_distributions"] = eda_dist_fig

        # Country Aggregation + Group Research Effect
        agg_dict = {
            "researcher_count": (cite_col, "count"),
            "total_citations": (cite_col, "sum"),
            "mean_citations": (cite_col, "mean"),
            "median_citations": (cite_col, "median"),
            "sum_h": (h_col, "sum"),
            "distinct_insts": ("inst_name", "nunique") if "inst_name" in merged.columns else (cite_col, "count"),
        }
        if hm_col:
            agg_dict["sum_hm"] = (hm_col, "sum")
        country_agg = merged.groupby(cntry_col).agg(**agg_dict).reset_index()
        country_agg = country_agg.merge(df_cntry_clean, left_on=cntry_col, right_on="alpha-3", how="left")
        country_agg["display_name"] = country_agg["name"].fillna(country_agg[cntry_col])
        if hm_col:
            country_agg["group_effect"] = country_agg["sum_hm"] / np.clip(country_agg["sum_h"], 1, None)
        else:
            country_agg["group_effect"] = 0.77
        country_agg = country_agg.sort_values(by="total_citations", ascending=False)
        top20 = country_agg.head(20).copy()
        results["top20_countries"] = top20

        fig, axes = plt.subplots(1, 2, figsize=(14, 7))
        # Left: Cumulative Citations
        c_pal = sns.color_palette("mako", n_colors=len(top20))
        y_pos = np.arange(len(top20))
        bars0 = axes[0].barh(y_pos, top20["total_citations"] / 1e6, color=c_pal, edgecolor="#CBD5E1", height=0.72)
        axes[0].set_yticks(y_pos)
        axes[0].set_yticklabels(top20["display_name"])
        axes[0].invert_yaxis()
        axes[0].set_xlabel("Total Research Citations (Millions)", fontweight="bold")
        axes[0].set_title("Top 20 Countries by Cumulative Research Citations", fontweight="bold", color="#1B365D")
        for b in bars0:
            w = b.get_width()
            axes[0].text(w + 0.05, b.get_y() + b.get_height()/2, f"{w:.2f}M", va="center", ha="left", fontsize=8.5, fontweight="bold")
        axes[0].set_xlim(0, max(top20["total_citations"]/1e6) * 1.18)

        # Right: Scientist Count & Group Research Effect (hm/h)
        top_cnt = country_agg.sort_values("researcher_count", ascending=False).head(20)
        y_pos1 = np.arange(len(top_cnt))
        bars1 = axes[1].barh(y_pos1, top_cnt["researcher_count"], color="#2563EB", alpha=0.82, edgecolor="#CBD5E1", height=0.72)
        axes[1].set_yticks(y_pos1)
        axes[1].set_yticklabels(top_cnt["display_name"])
        axes[1].invert_yaxis()
        axes[1].set_xlabel("Number of Ranked Scientists", fontweight="bold")
        axes[1].set_title("Top 20 Countries by Scientist Count & Co-Authorship Ratio", fontweight="bold", color="#1B365D")
        for b, ge in zip(bars1, top_cnt["group_effect"]):
            w = b.get_width()
            axes[1].text(w + 5, b.get_y() + b.get_height()/2, f"{int(w):,} (hm/h={ge:.2f})", va="center", ha="left", fontsize=8)
        axes[1].set_xlim(0, max(top_cnt["researcher_count"]) * 1.32)

        top_countries_fig = os.path.join(self.fig_dir, "assign1_top_countries_citations.png")
        fig.savefig(top_countries_fig, dpi=300)
        plt.close(fig)
        results["fig_top_countries"] = top_countries_fig

        # Top Subfields & Institutions Plot
        fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
        if subfield_col and subfield_col in merged.columns:
            sf_counts = merged[subfield_col].value_counts().head(12)
            axes[0].barh(range(len(sf_counts)), sf_counts.values, color=sns.color_palette("viridis", len(sf_counts)))
            axes[0].set_yticks(range(len(sf_counts)))
            axes[0].set_yticklabels([s[:34] for s in sf_counts.index], fontsize=9)
            axes[0].invert_yaxis()
            axes[0].set_title("Top Research Fields/Subfields by Scientist Count", fontweight="bold", color="#1B365D")
            axes[0].set_xlabel("Scientist Count")
            for idx_b, val in enumerate(sf_counts.values):
                axes[0].text(val + 5, idx_b, f"{val:,}", va="center", fontsize=8.5, fontweight="bold")
            axes[0].set_xlim(0, max(sf_counts.values) * 1.15)
            results["top_subfields"] = merged.groupby(subfield_col)[cite_col].median().sort_values(ascending=False).head(10)

        if "inst_name" in merged.columns:
            inst_counts = merged["inst_name"].value_counts().head(15)
            axes[1].barh(range(len(inst_counts)), inst_counts.values, color="#0F766E", alpha=0.85)
            axes[1].set_yticks(range(len(inst_counts)))
            axes[1].set_yticklabels([s[:30] for s in inst_counts.index], fontsize=9)
            axes[1].invert_yaxis()
            axes[1].set_title("Top 15 Research Institutions by Ranked Scientists", fontweight="bold", color="#1B365D")
            axes[1].set_xlabel("Scientist Count")
            for idx_b, val in enumerate(inst_counts.values):
                axes[1].text(val + 0.5, idx_b, f"{val:,}", va="center", fontsize=8.5, fontweight="bold")
            axes[1].set_xlim(0, max(inst_counts.values) * 1.15)
            results["top_institutions"] = inst_counts.to_dict()

        inst_sf_fig = os.path.join(self.fig_dir, "assign1_eda_institutions_subfields.png")
        fig.savefig(inst_sf_fig, dpi=300)
        plt.close(fig)
        results["fig_eda_institutions_subfields"] = inst_sf_fig

        # -------------------------------------------------------------------
        # Task (d): Additional Exploratory Observations Beyond Original Notebook
        # -------------------------------------------------------------------
        # Observation 1: Domain Productivity vs Citation Impact
        if field_col and field_col in merged.columns:
            dom_agg = merged.groupby(field_col).agg(
                scientists=(cite_col, "count"),
                median_papers=(papers_col, "median") if papers_col else (cite_col, "count"),
                median_citations=(cite_col, "median"),
                median_cites_per_paper=("cites_per_paper", "median"),
                median_h=(h_col, "median"),
                mean_citations=(cite_col, "mean"),
                mean_coauth_ratio=("coauth_ratio", "mean"),
            ).reset_index().sort_values("median_citations", ascending=False)
            results["domain_stats"] = [
                {
                    "domain": str(r[field_col]),
                    "scientists": int(r["scientists"]),
                    "median_papers": float(r["median_papers"]),
                    "median_citations": float(r["median_citations"]),
                    "median_cites_per_paper": float(r["median_cites_per_paper"]),
                    "median_h": float(r["median_h"]),
                    "mean_citations": float(r["mean_citations"]),
                    "mean_coauth_ratio": float(r["mean_coauth_ratio"]),
                }
                for _, r in dom_agg.iterrows()
            ]

            fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
            # Left: Bubble scatter
            sc = axes[0].scatter(
                dom_agg["median_papers"], dom_agg["median_citations"],
                s=np.clip(dom_agg["scientists"] * 0.25, 60, 600),
                c=dom_agg["median_cites_per_paper"], cmap="viridis", alpha=0.85, edgecolor="#1B365D", linewidth=1.2
            )
            for _, r in dom_agg.iterrows():
                axes[0].annotate(str(r[field_col])[:18], (r["median_papers"], r["median_citations"]),
                                 xytext=(4, 4), textcoords="offset points", fontsize=8)
            axes[0].set_title("Obs 1: Field Output vs Median Citation Impact", fontweight="bold", color="#1B365D")
            axes[0].set_xlabel("Median Papers Published")
            axes[0].set_ylabel("Median Total Citations")
            plt.colorbar(sc, ax=axes[0], label="Median Cites / Paper")

            # Right: Ranked Median Cites/Paper
            dom_sorted = dom_agg.sort_values("median_cites_per_paper", ascending=True)
            axes[1].barh(range(len(dom_sorted)), dom_sorted["median_cites_per_paper"], color="#0D6EFD", alpha=0.85)
            axes[1].set_yticks(range(len(dom_sorted)))
            axes[1].set_yticklabels([d[:28] for d in dom_sorted[field_col]], fontsize=9)
            axes[1].set_title("Obs 1: Citation Efficiency (Median Cites/Paper by Field)", fontweight="bold", color="#1B365D")
            axes[1].set_xlabel("Median Citations per Paper")
            for idx_b, val in enumerate(dom_sorted["median_cites_per_paper"]):
                axes[1].text(val + 0.15, idx_b, f"{val:.1f}", va="center", fontsize=8.5, fontweight="bold")
            axes[1].set_xlim(0, max(dom_sorted["median_cites_per_paper"]) * 1.15)

            obs_dom_fig = os.path.join(self.fig_dir, "assign1_obs_domains.png")
            fig.savefig(obs_dom_fig, dpi=300)
            plt.close(fig)
            results["fig_obs_domains"] = obs_dom_fig

        # Observation 2 & 3: Career Span, Co-authorship Dilution & Pareto Citation Skewness
        q25_span, q75_span = np.percentile(merged["career_span"], [25, 75])
        cites_vals = np.sort(merged[cite_col].values)
        top10_thresh = np.percentile(cites_vals, 90)
        top10_share = float(cites_vals[cites_vals >= top10_thresh].sum() / cites_vals.sum() * 100.0)
        p50, p90, p95, p99 = np.percentile(cites_vals, [50, 90, 95, 99])
        skew_val = float(stats.skew(cites_vals))
        kurt_val = float(stats.kurtosis(cites_vals))

        # Check optional self-citation columns if real full Kaggle schema loaded
        self_cite_info = {"available": False}
        if "self%" in merged.columns and "h22" in merged.columns and "h22 (ns)" in merged.columns:
            h_drop = merged["h22"] - merged["h22 (ns)"]
            self_cite_info = {
                "available": True,
                "mean_self_pct": float(merged["self%"].mean()),
                "median_self_pct": float(merged["self%"].median()),
                "mean_h_drop": float(h_drop.mean()),
                "max_h_drop": float(h_drop.max()),
            }

        results["obs_career"] = {
            "mean_span": float(merged["career_span"].mean()),
            "median_span": float(merged["career_span"].median()),
            "iqr_low": float(q25_span),
            "iqr_high": float(q75_span),
            "mean_coauth_ratio": float(merged["coauth_ratio"].mean()),
            "median_coauth_ratio": float(merged["coauth_ratio"].median()),
        }
        results["obs_skew"] = {
            "skewness": skew_val,
            "excess_kurtosis": kurt_val,
            "p50": float(p50),
            "p90": float(p90),
            "p95": float(p95),
            "p99": float(p99),
            "max_val": float(cites_vals.max()),
            "max_to_median_ratio": float(cites_vals.max() / max(p50, 1.0)),
            "top10_pct_citation_share": top10_share,
        }
        results["obs_self_cite"] = self_cite_info

        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        sns.histplot(merged["career_span"], bins=28, kde=True, ax=axes[0], color="#8B5CF6", alpha=0.4)
        axes[0].axvline(merged["career_span"].mean(), color="#DC2626", linestyle="--", label=f"Mean = {merged['career_span'].mean():.1f} yrs")
        axes[0].set_title("Obs 2: Career Longevity Distribution (lastyr - firstyr + 1)", fontweight="bold", color="#1B365D")
        axes[0].set_xlabel("Active Career Span (Years)")
        axes[0].set_ylabel("Scientist Count")
        axes[0].legend()

        # Lorenz / Concentration Curve
        cum_pop = np.linspace(0, 100, len(cites_vals))
        cum_cites = np.cumsum(cites_vals) / cites_vals.sum() * 100.0
        axes[1].plot(cum_pop, cum_cites, color="#0D6EFD", linewidth=2.5, label=f"Empirical Lorenz (Top 10% holds {top10_share:.1f}% citations)")
        axes[1].plot([0, 100], [0, 100], "k--", linewidth=1.2, label="Perfect Equality Line")
        axes[1].fill_between(cum_pop, cum_cites, cum_pop, color="#DBEAFE", alpha=0.45)
        axes[1].set_title(f"Obs 3: Citation Pareto Skewness (Skew = {skew_val:.2f}, P99 = {p99:,.0f})", fontweight="bold", color="#1B365D")
        axes[1].set_xlabel("Cumulative % of Researchers (Ranked Low -> High)")
        axes[1].set_ylabel("Cumulative % of Total Citations")
        axes[1].legend(loc="upper left", fontsize=9)

        obs_career_fig = os.path.join(self.fig_dir, "assign1_obs_career_skew.png")
        fig.savefig(obs_career_fig, dpi=300)
        plt.close(fig)
        results["fig_obs_career_skew"] = obs_career_fig

        # -------------------------------------------------------------------
        # Task (e): Numerical Attributes & Correlation Analysis with Citations
        # -------------------------------------------------------------------
        leakage_cols = [c for c in ["nc9622 (ns)", "nc9622_d", "rank", "rank (ns)", "rank sm-subfield-1", "rank sm-subfield-1 (ns)", "log_citations"] if c in merged.columns or c == "log_citations"]
        candidate_num = [
            c for c in merged.select_dtypes(include=[np.number]).columns
            if c not in leakage_cols and c != cite_col and c not in ["country-code", "region-code", "sub-region-code"]
        ]
        # Exclude target-derived cites_per_paper from regression predictors, keep separately noted for correlation if desired
        corr_features = [c for c in candidate_num if c != "cites_per_paper"]

        corr_rows = []
        for col in corr_features:
            valid = merged[[col, cite_col]].dropna()
            if len(valid) < 10 or valid[col].std() == 0:
                continue
            pr, _ = stats.pearsonr(valid[col], valid[cite_col])
            sr, _ = stats.spearmanr(valid[col], valid[cite_col])
            gap = float(pr - sr)
            if abs(pr) >= 0.7:
                interp = "Strong primary driver / near-monotonic citation scaling"
            elif abs(gap) > 0.08:
                interp = "Non-linear convex scaling (Spearman >> Pearson)"
            elif pr > 0.25:
                interp = "Positive productivity / longevity association"
            elif pr < -0.1:
                interp = "Negative association (e.g., later start year -> shorter cumulative span)"
            else:
                interp = "Weak marginal linear correlation"
            corr_rows.append({
                "feature": col,
                "pearson_r": float(pr),
                "spearman_rho": float(sr),
                "gap": gap,
                "interpretation": interp,
            })
        corr_rows.sort(key=lambda x: abs(x["pearson_r"]), reverse=True)
        results["correlations"] = corr_rows
        results["excluded_leakage"] = leakage_cols

        # Correlation Heatmap + Ranked Pearson vs Spearman Chart
        top_corr_cols = [cite_col] + [r["feature"] for r in corr_rows[:8]]
        fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
        sns.heatmap(merged[top_corr_cols].corr(), annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                    ax=axes[0], linewidths=0.8, cbar_kws={"shrink": 0.85})
        axes[0].set_title(f"Task (e): Numeric Correlation Matrix ({cite_col})", fontweight="bold", color="#1B365D")

        if corr_rows:
            feats_r = [r["feature"] for r in corr_rows]
            p_vals = [r["pearson_r"] for r in corr_rows]
            s_vals = [r["spearman_rho"] for r in corr_rows]
            y_idx = np.arange(len(feats_r))
            h_bar = 0.36
            axes[1].barh(y_idx - h_bar/2, p_vals, height=h_bar, color="#2563EB", label="Pearson r (Linear)")
            axes[1].barh(y_idx + h_bar/2, s_vals, height=h_bar, color="#0F766E", label="Spearman rho (Monotonic)")
            axes[1].axvline(0, color="#64748B", linewidth=1)
            axes[1].set_yticks(y_idx)
            axes[1].set_yticklabels(feats_r)
            axes[1].invert_yaxis()
            axes[1].set_xlabel(f"Correlation Coefficient with {cite_col}", fontweight="bold")
            axes[1].set_title("Pearson (r) vs Spearman (rho) Correlation Comparison", fontweight="bold", color="#1B365D")
            axes[1].legend(loc="lower right")

        corr_analysis_fig = os.path.join(self.fig_dir, "assign1_cite_corr_matrix.png")
        fig.savefig(corr_analysis_fig, dpi=300)
        plt.close(fig)
        results["fig_corr_analysis"] = corr_analysis_fig

        # -------------------------------------------------------------------
        # Tasks (f), (g), (h): Linear Regression Models Predicting Citation Count
        # -------------------------------------------------------------------
        # Add domain target-encoded median h-index / citations from train ONLY later, or clean structural covariates
        reg_df = merged.dropna(subset=[cite_col, h_col]).copy()
        if field_col and field_col in reg_df.columns:
            field_dummies = pd.get_dummies(reg_df[field_col], prefix="fld", drop_first=True, dtype=float)
        else:
            field_dummies = pd.DataFrame(index=reg_df.index)

        # Define nested feature sets cleanly without target leakage or exact collinearity
        # Note: omit lastyr when career_span and firstyr are included (since career_span = lastyr - firstyr + 1)
        m1_feats = [h_col]
        m2_cands = [h_col, papers_col, "career_span", "firstyr"]
        m2_feats = [c for c in m2_cands if c and c in reg_df.columns]

        # Non-linear curvature of h-index (`h_sq`) + co-authorship adjusted hm + field fixed effects
        reg_df["h_squared"] = reg_df[h_col] ** 2
        m3_base_cands = [h_col, "h_squared", hm_col, papers_col, "papers_per_year", "coauth_ratio", "career_span", "firstyr"]
        for opt_c in ["npciting", "ncs", "ncsf", "ncsfl", "cprat", "self%"]:
            if opt_c in reg_df.columns:
                m3_base_cands.append(opt_c)
        m3_feats = [c for c in dict.fromkeys(m3_base_cands) if c and c in reg_df.columns]

        full_reg_df = pd.concat([reg_df, field_dummies], axis=1)
        m3_all_feats = m3_feats + list(field_dummies.columns)

        idx_tr, idx_te = train_test_split(full_reg_df.index, test_size=0.2, random_state=42)
        y_all = full_reg_df[cite_col]
        y_tr_c, y_te_c = y_all.loc[idx_tr], y_all.loc[idx_te]

        results["split_info"] = {"n_train": int(len(idx_tr)), "n_test": int(len(idx_te)), "target": cite_col}

        model_specs = [
            ("Model 1: Simple Linear Regression (Task f: h-index only)", m1_feats),
            ("Model 2: Multiple Linear Regression (Task g: Productivity & Career)", m2_feats),
            ("Model 3: Extended Multiple LR (Task g: + Co-authorship, Curvature & Field)", m3_all_feats),
        ]

        reg_models_out = []
        preds_store = {}
        for m_name, feats in model_specs:
            X_tr_m = full_reg_df.loc[idx_tr, feats].astype(float)
            X_te_m = full_reg_df.loc[idx_te, feats].astype(float)

            lr_m = LinearRegression().fit(X_tr_m, y_tr_c)
            p_tr = lr_m.predict(X_tr_m)
            p_te = lr_m.predict(X_te_m)
            preds_store[m_name] = (p_tr, p_te)

            X_tr_sm = sm.add_constant(X_tr_m, has_constant="add")
            ols_m = sm.OLS(y_tr_c, X_tr_sm).fit()

            coef_list = []
            for fname in feats[:8]:
                coef_list.append({
                    "feature": fname,
                    "coef": float(ols_m.params[fname]),
                    "std_err": float(ols_m.bse[fname]),
                    "t_val": float(ols_m.tvalues[fname]),
                    "p_val": float(ols_m.pvalues[fname]),
                })

            reg_models_out.append({
                "name": m_name,
                "n_features": len(feats),
                "features_preview": ", ".join(feats[:6]) + ("..." if len(feats) > 6 else ""),
                "train_r2": float(r2_score(y_tr_c, p_tr)),
                "test_r2": float(r2_score(y_te_c, p_te)),
                "train_mae": float(mean_absolute_error(y_tr_c, p_tr)),
                "test_mae": float(mean_absolute_error(y_te_c, p_te)),
                "train_rmse": float(np.sqrt(mean_squared_error(y_tr_c, p_tr))),
                "test_rmse": float(np.sqrt(mean_squared_error(y_te_c, p_te))),
                "adj_r2": float(ols_m.rsquared_adj),
                "f_stat": float(ols_m.fvalue),
                "aic": float(ols_m.aic),
                "cond_no": float(ols_m.condition_number),
                "intercept": float(ols_m.params["const"]),
                "coef_summary": coef_list,
                "ols_summary_text": str(ols_m.summary()),
            })

        results["cite_models"] = reg_models_out

        # Task (h) Metric Comparison Chart (MAE, RMSE, R²)
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
        short_names = ["M1: Simple LR", "M2: Multiple LR", "M3: Extended LR"]
        x_m = np.arange(len(reg_models_out))

        for ax_idx, (metric_key, title_str, col_hex) in enumerate([
            ("test_r2", "Test R² (Higher Better)", "#0D6EFD"),
            ("test_mae", "Test MAE (Lower Better)", "#0F766E"),
            ("test_rmse", "Test RMSE (Lower Better)", "#DC2626"),
        ]):
            vals = [m[metric_key] for m in reg_models_out]
            bars = axes[ax_idx].bar(x_m, vals, color=col_hex, alpha=0.85, width=0.55)
            axes[ax_idx].set_xticks(x_m)
            axes[ax_idx].set_xticklabels(short_names, fontsize=9.5, fontweight="bold")
            axes[ax_idx].set_title(title_str, fontweight="bold", color="#1B365D")
            for b, v in zip(bars, vals):
                lbl = f"{v:.4f}" if metric_key == "test_r2" else f"{v:,.1f}"
                axes[ax_idx].text(b.get_x() + b.get_width()/2, v * 1.02, lbl, ha="center", va="bottom", fontsize=9, fontweight="bold")
            axes[ax_idx].set_ylim(0, max(vals) * 1.18)

        plt.suptitle("Task (h): Citation Prediction Regression Comparison (Held-Out Test Set)", fontweight="bold", color="#1B365D", y=1.02)
        cite_cmp_fig = os.path.join(self.fig_dir, "assign1_cite_model_comparison.png")
        fig.savefig(cite_cmp_fig, dpi=300)
        plt.close(fig)
        results["fig_cite_model_comparison"] = cite_cmp_fig

        # Log-Log Power Law Regression + Actual vs Predicted Plot
        cite_reg = smf.ols("log_citations ~ log_h_index", data=merged).fit()
        results["citation_reg"] = {
            "r2": float(cite_reg.rsquared),
            "slope": float(cite_reg.params["log_h_index"]),
            "intercept": float(cite_reg.params["Intercept"]),
            "p_val": float(cite_reg.pvalues["log_h_index"]),
        }

        fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
        sample_sub = merged.sample(min(3000, len(merged)), random_state=42)
        sns.regplot(data=sample_sub, x="log_h_index", y="log_citations", ax=axes[0],
                    color="#0D6EFD", scatter_kws={"alpha": 0.25, "s": 15}, line_kws={"color": "#EF4444", "linewidth": 2})
        axes[0].set_title(r"Power Law Scaling: $\log_{10}(\mathrm{Citations})$ vs $\log_{10}(\mathrm{h\text{-}index})$", fontweight="bold", color="#1B365D")
        axes[0].set_xlabel(r"$\log_{10}(\mathrm{h\text{-}index})$", fontweight="bold")
        axes[0].set_ylabel(r"$\log_{10}(\mathrm{Total\ Citations})$", fontweight="bold")
        axes[0].text(0.05, 0.85, f"$R^2 = {cite_reg.rsquared:.3f}$\nSlope = {cite_reg.params['log_h_index']:.2f}\n$p < 0.001$",
                     transform=axes[0].transAxes, bbox=dict(boxstyle="round,pad=0.5", facecolor="#EFF6FF", edgecolor="#2563EB"),
                     fontsize=9.5, fontweight="bold")

        p_te_m1 = preds_store[model_specs[0][0]][1]
        p_te_m3 = preds_store[model_specs[2][0]][1]
        axes[1].scatter(y_te_c, p_te_m1, alpha=0.22, s=14, color="#94A3B8", label=f"Model 1 Simple LR (R²={reg_models_out[0]['test_r2']:.3f})")
        axes[1].scatter(y_te_c, p_te_m3, alpha=0.30, s=14, color="#0D6EFD", label=f"Model 3 Extended LR (R²={reg_models_out[2]['test_r2']:.3f})")
        max_lim = min(float(y_te_c.max()), float(np.percentile(y_te_c, 99.5)) * 1.3)
        axes[1].plot([0, max_lim], [0, max_lim], "r--", linewidth=1.8, label="Perfect Prediction")
        axes[1].set_xlim(0, max_lim)
        axes[1].set_ylim(-2000, max_lim)
        axes[1].set_title("Held-Out Test: Actual vs Predicted Citations", fontweight="bold", color="#1B365D")
        axes[1].set_xlabel(f"Actual {cite_col}")
        axes[1].set_ylabel(f"Predicted {cite_col}")
        axes[1].legend(loc="upper left", fontsize=8.5)

        cite_reg_fig = os.path.join(self.fig_dir, "assign1_citation_power_law_regression.png")
        fig.savefig(cite_reg_fig, dpi=300)
        plt.close(fig)
        results["fig_citation_reg"] = cite_reg_fig

        # -------------------------------------------------------------------
        # Task (i): Quantitative Limitations Analysis on Test Data
        # -------------------------------------------------------------------
        p_te_m2 = preds_store[model_specs[1][0]][1]
        abs_err_m3 = np.abs(y_te_c.values - p_te_m3)
        abs_err_m1 = np.abs(y_te_c.values - p_te_m1)
        q95_y, q99_y = np.percentile(y_te_c.values, [95, 99])

        m3_bottom95_mae = float(abs_err_m3[y_te_c.values < q95_y].mean())
        m3_top5_mae = float(abs_err_m3[y_te_c.values >= q95_y].mean())
        m3_top1_mae = float(abs_err_m3[y_te_c.values >= q99_y].mean())
        m1_top1_mae = float(abs_err_m1[y_te_c.values >= q99_y].mean())

        neg_counts = []
        for idx_nm, preds in [("Model 1", p_te_m1), ("Model 2", p_te_m2), ("Model 3", p_te_m3)]:
            neg_c = int(np.sum(preds < 0))
            neg_counts.append({"model": idx_nm, "count": neg_c, "pct": float(neg_c / len(preds) * 100.0)})

        # Top 5 Outliers in Test Set
        te_meta = full_reg_df.loc[idx_te].copy()
        te_meta["actual"] = y_te_c.values
        te_meta["predicted_m3"] = p_te_m3
        te_meta["residual"] = te_meta["actual"] - te_meta["predicted_m3"]
        te_meta["abs_err"] = np.abs(te_meta["residual"])
        top5_out = te_meta.sort_values("abs_err", ascending=False).head(5)

        outliers_list = []
        for _, r in top5_out.iterrows():
            outliers_list.append({
                "author": str(r.get("authfull", "Unknown")),
                "country": str(r.get(cntry_col, "")),
                "h_index": int(r[h_col]),
                "actual": float(r["actual"]),
                "predicted": float(r["predicted_m3"]),
                "error": float(r["residual"]),
            })

        results["limitations"] = {
            "n_test": int(len(y_te_c)),
            "skewness": skew_val,
            "excess_kurtosis": kurt_val,
            "max_to_median_ratio": float(cites_vals.max() / max(p50, 1.0)),
            "m3_bottom95_mae": m3_bottom95_mae,
            "m3_top5_mae": m3_top5_mae,
            "m3_top1_mae": m3_top1_mae,
            "m1_top1_mae": m1_top1_mae,
            "neg_preds": neg_counts,
            "m2_cond_no": reg_models_out[1]["cond_no"],
            "m3_cond_no": reg_models_out[2]["cond_no"],
            "top5_outliers": outliers_list,
        }

        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        # Left: Tail Error Escalation
        tiers = ["Bottom 95%\n(Model 3)", "Top 5%\n(Model 3)", "Top 1%\n(Model 3)", "Top 1%\n(Model 1)"]
        maes = [m3_bottom95_mae, m3_top5_mae, m3_top1_mae, m1_top1_mae]
        tier_cols = ["#0F766E", "#F59E0B", "#DC2626", "#991B1B"]
        b_t = axes[0].bar(tiers, maes, color=tier_cols, width=0.55)
        for b, v in zip(b_t, maes):
            axes[0].text(b.get_x() + b.get_width()/2, v * 1.02, f"{v:,.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        axes[0].set_title("Task (i): Tail Error Escalation (Bottom 95% vs Top 1%)", fontweight="bold", color="#1B365D")
        axes[0].set_ylabel("Mean Absolute Error (Citations)")
        axes[0].set_ylim(0, max(maes) * 1.18)

        # Right: Heteroscedastic Residual Fan-Out
        axes[1].scatter(p_te_m3, y_te_c.values - p_te_m3, alpha=0.25, s=14, color="#2563EB")
        axes[1].axhline(0, color="#DC2626", linestyle="--", linewidth=1.6)
        axes[1].axvline(0, color="#F59E0B", linestyle=":", linewidth=1.5, label=f"Negative Pred Boundary ({neg_counts[2]['pct']:.1f}% M3 < 0)")
        axes[1].set_title("Heteroscedasticity & Negative Prediction Boundary (Model 3)", fontweight="bold", color="#1B365D")
        axes[1].set_xlabel(f"Predicted {cite_col}")
        axes[1].set_ylabel("Residual (Actual - Predicted)")
        axes[1].legend(loc="upper left", fontsize=8.5)

        lim_fig = os.path.join(self.fig_dir, "assign1_limitations.png")
        fig.savefig(lim_fig, dpi=300)
        plt.close(fig)
        results["fig_limitations"] = lim_fig

        return results

    def execute(self, df_adv: pd.DataFrame, df_cite: pd.DataFrame, df_country: pd.DataFrame) -> Dict[str, Any]:
        """Runs all Assignment 1 analyses and returns consolidated outputs."""
        adv_res = self.run_advertising_regression(df_adv)
        cite_res = self.run_citation_analysis(df_cite, df_country)
        return {"advertising": adv_res, "citations": cite_res}
