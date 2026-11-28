"""Assignment 1 Pipeline: Linear Regression & Stanford Citation Analysis.

Executes complete statistical modeling, OLS regression, hypothesis testing,
residual diagnostics, and geographic impact analysis. Generates publication-grade
visualizations and structured metrics.
"""

import os
import logging
from typing import Dict, Any, Tuple
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf

logger = logging.getLogger("Assignment1")


class Assignment1Pipeline:
    """End-to-end execution of Assignment 1 tasks (a) through (j)."""

    def __init__(self, output_dir: str = "./output"):
        self.output_dir = os.path.abspath(output_dir)
        self.fig_dir = os.path.join(self.output_dir, "figures")
        os.makedirs(self.fig_dir, exist_ok=True)
        # Apply clean publication aesthetics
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

    def run_advertising_regression(self, df_adv: pd.DataFrame) -> Dict[str, Any]:
        """Runs Simple and Multiple OLS Regression on the Advertising dataset."""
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
            "intercept": simple_model.params["Intercept"],
            "tv_coef": simple_model.params["TV"],
            "r2": simple_model.rsquared,
            "adj_r2": simple_model.rsquared_adj,
            "f_stat": simple_model.fvalue,
            "p_val": simple_model.f_pvalue,
        }

        # 4. Multiple OLS: Sales ~ TV + Radio + Newspaper
        multi_model = smf.ols("Sales ~ TV + Radio + Newspaper", data=df_adv).fit()
        results["multi_model"] = {
            "r2": multi_model.rsquared,
            "adj_r2": multi_model.rsquared_adj,
            "f_stat": multi_model.fvalue,
            "f_pvalue": multi_model.f_pvalue,
            "aic": multi_model.aic,
            "bic": multi_model.bic,
            "summary_text": str(multi_model.summary()),
            "coefficients": {
                name: {
                    "coef": multi_model.params[name],
                    "std_err": multi_model.bse[name],
                    "t_val": multi_model.tvalues[name],
                    "p_val": multi_model.pvalues[name],
                    "ci_lower": multi_model.conf_int().loc[name, 0],
                    "ci_upper": multi_model.conf_int().loc[name, 1],
                }
                for name in multi_model.params.index
            },
        }

        # 5. Interaction Model: Sales ~ TV + Radio + TV:Radio
        inter_model = smf.ols("Sales ~ TV + Radio + TV:Radio", data=df_adv).fit()
        results["inter_model"] = {
            "r2": inter_model.rsquared,
            "adj_r2": inter_model.rsquared_adj,
            "interaction_coef": inter_model.params["TV:Radio"],
            "interaction_pval": inter_model.pvalues["TV:Radio"],
        }

        # 6. Residual Diagnostic Suite (4-panel)
        fitted = multi_model.fittedvalues
        residuals = multi_model.resid
        std_residuals = multi_model.get_influence().resid_studentized_internal
        leverage = multi_model.get_influence().hat_matrix_diag

        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        # (a) Residuals vs Fitted
        ax0 = axes[0, 0]
        ax0.scatter(fitted, residuals, alpha=0.7, color="#0D6EFD", edgecolors="none")
        ax0.axhline(0, color="#EF4444", linestyle="--", linewidth=1.5)
        ax0.set_title("Residuals vs Fitted Values (Homoscedasticity)", fontweight="bold")
        ax0.set_xlabel("Fitted Sales Values")
        ax0.set_ylabel("Residuals")

        # (b) Normal Q-Q Plot
        ax1 = axes[0, 1]
        sm.qqplot(std_residuals, line="45", fit=True, ax=ax1, color="#0F766E")
        ax1.set_title("Normal Q-Q Plot (Normality of Residuals)", fontweight="bold")

        # (c) Scale-Location Plot
        ax2 = axes[1, 0]
        ax2.scatter(fitted, np.sqrt(np.abs(std_residuals)), alpha=0.7, color="#8B5CF6")
        ax2.set_title("Scale-Location (Homoscedasticity Check)", fontweight="bold")
        ax2.set_xlabel("Fitted Sales Values")
        ax2.set_ylabel(r"$\sqrt{|\mathrm{Standardized\ Residuals}|}$")

        # (d) Residuals vs Leverage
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

    def run_citation_analysis(self, df_cite: pd.DataFrame, df_country: pd.DataFrame) -> Dict[str, Any]:
        """Runs Stanford Citation Analysis and Country-Level Aggregation."""
        logger.info("Executing Stanford Citation Analysis & Geographic Aggregations...")
        results = {}

        # Clean column names
        df = df_cite.copy()
        if "nc9620 (ns)" in df.columns:
            cite_col = "nc9620 (ns)"
        elif "nc9620" in df.columns:
            cite_col = "nc9620"
        else:
            cite_col = [c for c in df.columns if "nc" in c or "cite" in c.lower()][0]

        h_col = "h20 (ns)" if "h20 (ns)" in df.columns else ("h20" if "h20" in df.columns else "h_index")
        cntry_col = "cntry" if "cntry" in df.columns else "country"

        # Handle nulls & anomalies
        df = df.dropna(subset=[cite_col, cntry_col]).copy()
        df[cite_col] = pd.to_numeric(df[cite_col], errors="coerce").fillna(0)
        df = df[df[cite_col] > 0]
        df["log_citations"] = np.log10(df[cite_col])

        if h_col in df.columns:
            df[h_col] = pd.to_numeric(df[h_col], errors="coerce").fillna(1)
            df["log_h_index"] = np.log10(np.clip(df[h_col], 1, None))

        results["total_researchers"] = len(df)
        results["median_citations"] = df[cite_col].median()
        results["mean_citations"] = df[cite_col].mean()

        # 1. Country-Level Aggregation
        country_agg = df.groupby(cntry_col).agg(
            researcher_count=(cite_col, "count"),
            total_citations=(cite_col, "sum"),
            mean_citations=(cite_col, "mean"),
            median_citations=(cite_col, "median"),
        ).reset_index()

        # Merge with ISO country metadata
        country_agg = country_agg.merge(
            df_country, left_on=cntry_col, right_on="alpha-3", how="left"
        )
        country_agg["display_name"] = country_agg["name"].fillna(country_agg[cntry_col])
        country_agg = country_agg.sort_values(by="total_citations", ascending=False)
        top20 = country_agg.head(20).copy()
        results["top20_countries"] = top20

        # Plot Top 20 Countries Horizontal Bar Chart
        fig, ax = plt.subplots(figsize=(10, 8))
        colors = sns.color_palette("mako", n_colors=20)
        y_pos = np.arange(len(top20))
        bars = ax.barh(y_pos, top20["total_citations"] / 1e6, color=colors, edgecolor="#CBD5E1", height=0.7)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(top20["display_name"])
        ax.invert_yaxis()
        ax.set_xlabel("Total Research Citations (Millions)", fontweight="bold")
        ax.set_title("Top 20 Nations by Research Citation Volume", fontweight="bold", color="#1B365D", pad=12)

        # Annotate exact numbers
        for bar in bars:
            width = bar.get_width()
            ax.text(width + 0.1, bar.get_y() + bar.get_height() / 2, f"{width:.2f}M",
                    va="center", ha="left", fontsize=9, color="#1F2937", fontweight="bold")

        ax.set_xlim(0, max(top20["total_citations"] / 1e6) * 1.15)
        top_countries_fig = os.path.join(self.fig_dir, "assign1_top_countries_citations.png")
        fig.savefig(top_countries_fig, dpi=300)
        plt.close(fig)
        results["fig_top_countries"] = top_countries_fig

        # 2. Citation vs H-Index Regression
        if h_col in df.columns:
            cite_reg = smf.ols(f"log_citations ~ log_h_index", data=df).fit()
            results["citation_reg"] = {
                "r2": cite_reg.rsquared,
                "slope": cite_reg.params["log_h_index"],
                "intercept": cite_reg.params["Intercept"],
                "p_val": cite_reg.pvalues["log_h_index"],
            }

            fig, ax = plt.subplots(figsize=(8, 6))
            sample_sub = df.sample(min(3000, len(df)), random_state=42)
            sns.regplot(data=sample_sub, x="log_h_index", y="log_citations", ax=ax,
                        color="#0D6EFD", scatter_kws={"alpha": 0.25, "s": 15}, line_kws={"color": "#EF4444", "linewidth": 2})
            ax.set_title(r"Global Research Power Law: $\log_{10}(\mathrm{Citations})$ vs $\log_{10}(\mathrm{h\text{-}index})$",
                         fontweight="bold", color="#1B365D", pad=12)
            ax.set_xlabel(r"$\log_{10}(\mathrm{h\text{-}index})$", fontweight="bold")
            ax.set_ylabel(r"$\log_{10}(\mathrm{Total\ Citations})$", fontweight="bold")
            ax.text(0.05, 0.90, f"$R^2 = {cite_reg.rsquared:.3f}$\nSlope = {cite_reg.params['log_h_index']:.2f}\n$p < 0.001$",
                    transform=ax.transAxes, bbox=dict(boxstyle="round,pad=0.5", facecolor="#EFF6FF", edgecolor="#2563EB"),
                    fontsize=10, fontweight="bold")

            cite_reg_fig = os.path.join(self.fig_dir, "assign1_citation_power_law_regression.png")
            fig.savefig(cite_reg_fig, dpi=300)
            plt.close(fig)
            results["fig_citation_reg"] = cite_reg_fig

        # 3. Subfield Distribution
        if "subfield_1_name" in df.columns:
            subfield_agg = df.groupby("subfield_1_name")[cite_col].median().sort_values(ascending=False).head(10)
            results["top_subfields"] = subfield_agg

        return results

    def execute(self, df_adv: pd.DataFrame, df_cite: pd.DataFrame, df_country: pd.DataFrame) -> Dict[str, Any]:
        """Runs all Assignment 1 analyses and returns consolidated outputs."""
        adv_res = self.run_advertising_regression(df_adv)
        cite_res = self.run_citation_analysis(df_cite, df_country)
        return {"advertising": adv_res, "citations": cite_res}
