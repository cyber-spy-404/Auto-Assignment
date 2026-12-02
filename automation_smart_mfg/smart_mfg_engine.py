"""Analytical Engine for Smart Manufacturing Predictive Maintenance & Exam Verification.

Implements:
- Part 1 Task A: Integrity verification, leakage removal, domain feature engineering, stratified split
- Part 1 Task B: Leakage-free ColumnTransformer pipelines (LogReg, Random Forest, XGBoost) sorted by PR-AUC
- Part 1 Task C: Operational cost threshold sweep (0.10 to 0.90) & optimal policy vs. 0.50 default
- Part 1 Task D: Feature importance ranking & shop-floor policy insights
- Part 2 Q1 & Q2: Programmatic verification of IoT quarantine/standardization & confusion matrix metrics
"""

import os
import sys
import platform
import logging
from typing import Dict, Any

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix,
    precision_recall_curve, roc_curve,
)

logger = logging.getLogger("SmartMfgEngine")

plt.rcParams.update(
    {
        "figure.dpi": 180,
        "savefig.dpi": 220,
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "font.family": "DejaVu Sans",
    }
)


class SmartManufacturingPipeline:
    """Executes all coding challenge tasks (A-D) and exam key verifications (Q1-Q2)."""

    COST_FN = 50000
    COST_FP = 2500
    COST_TP = 5000

    def __init__(self, df_raw: pd.DataFrame, metadata: Dict[str, Any], viz_dir: str):
        self.df_raw = df_raw.copy()
        self.metadata = dict(metadata)
        self.viz_dir = os.path.abspath(viz_dir)
        os.makedirs(self.viz_dir, exist_ok=True)
        self.figures: Dict[str, str] = {}

    def _save_fig(self, fig: plt.Figure, key: str, filename: str) -> str:
        path = os.path.join(self.viz_dir, filename)
        fig.savefig(path, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        self.figures[key] = path
        logger.info(f"Saved figure [{key}]: {filename}")
        return path

    def run_all(self) -> Dict[str, Any]:
        sns.set_theme(style="whitegrid")
        df = self.df_raw.copy()

        # ---------------- Task A ----------------
        df["Temp diff [K]"] = df["Process temperature [K]"] - df["Air temperature [K]"]
        df["Mechanical Power [W]"] = df["Torque [Nm]"] * (df["Rotational speed [rpm]"] * 2 * np.pi / 60.0)

        target = "Machine failure"
        drop_cols = ["UDI", "Product ID", "TWF", "HDF", "PWF", "OSF", "RNF"]
        X = df.drop(columns=drop_cols + [target])
        y = df[target]

        numeric_features = [c for c in X.columns if c != "Type"]
        categorical_features = ["Type"]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.20, random_state=42, stratify=y
        )

        # Fig 1: Task A Domain Features
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
        sns.boxplot(data=df, x="Machine failure", y="Temp diff [K]", hue="Machine failure", palette=["#0D9488", "#E11D48"], legend=False, ax=axes[0])
        axes[0].set_xticks([0, 1])
        axes[0].set_xticklabels(["No Failure (0)", "Failure (1)"])
        axes[0].set_title("Task A: Thermal Differential (Temp diff [K]) vs. Failure")
        sns.boxplot(data=df, x="Machine failure", y="Mechanical Power [W]", hue="Machine failure", palette=["#1B365D", "#D97706"], legend=False, ax=axes[1])
        axes[1].set_xticks([0, 1])
        axes[1].set_xticklabels(["No Failure (0)", "Failure (1)"])
        axes[1].set_title("Task A: Mechanical Power [W] vs. Machine Failure")
        fig.tight_layout()
        self._save_fig(fig, "task_a", "01_task_a_domain_features.png")

        # ---------------- Task B ----------------
        preprocess_scaled = ColumnTransformer(
            [
                ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), numeric_features),
                ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical_features),
            ]
        )
        preprocess_tree = ColumnTransformer(
            [
                ("num", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric_features),
                ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical_features),
            ]
        )

        pos_weight = float((y_train == 0).sum() / (y_train == 1).sum())
        models = {
            "Logistic Regression": Pipeline(
                [("prep", preprocess_scaled), ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42))]
            ),
            "Random Forest": Pipeline(
                [("prep", preprocess_tree), ("clf", RandomForestClassifier(n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample", random_state=42, n_jobs=-1))]
            ),
            "XGBoost": Pipeline(
                [
                    ("prep", preprocess_tree),
                    (
                        "clf",
                        XGBClassifier(
                            n_estimators=350, max_depth=4, learning_rate=0.05,
                            subsample=0.9, colsample_bytree=0.9, eval_metric="logloss",
                            scale_pos_weight=pos_weight, random_state=42, n_jobs=4,
                        ),
                    ),
                ]
            ),
        }

        eval_rows = []
        probabilities = {}
        for name, model in models.items():
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
            y_prob = model.predict_proba(X_test)[:, 1]
            probabilities[name] = y_prob
            eval_rows.append(
                {
                    "Model": name,
                    "Accuracy": float(accuracy_score(y_test, y_pred)),
                    "Precision": float(precision_score(y_test, y_pred)),
                    "Recall": float(recall_score(y_test, y_pred)),
                    "F1": float(f1_score(y_test, y_pred)),
                    "ROC_AUC": float(roc_auc_score(y_test, y_prob)),
                    "PR_AUC": float(average_precision_score(y_test, y_prob)),
                }
            )

        results_df = pd.DataFrame(eval_rows).sort_values("PR_AUC", ascending=False).reset_index(drop=True)

        # Fig 2: Task B PR & ROC Curves
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6))
        colors_m = {"XGBoost": "#0D9488", "Random Forest": "#1B365D", "Logistic Regression": "#D97706"}
        for name, prob in probabilities.items():
            prec, rec, _ = precision_recall_curve(y_test, prob)
            ax1.plot(rec, prec, lw=2.1, color=colors_m[name], label=f"{name} (PR-AUC={average_precision_score(y_test, prob):.4f})")
            fpr, tpr, _ = roc_curve(y_test, prob)
            ax2.plot(fpr, tpr, lw=2.1, color=colors_m[name], label=f"{name} (ROC-AUC={roc_auc_score(y_test, prob):.4f})")
        ax1.axhline(float(y_test.mean()), ls="--", color="gray", lw=1.1, label=f"Baseline ({y_test.mean():.4f})")
        ax1.set_title("Task B: Precision-Recall Curves (Rare Event Focus)")
        ax1.set_xlabel("Recall")
        ax1.set_ylabel("Precision")
        ax1.legend(fontsize=8.5)
        ax2.plot([0, 1], [0, 1], "k--", alpha=0.5)
        ax2.set_title("Task B: ROC-AUC Discrimination Comparison")
        ax2.set_xlabel("False Positive Rate")
        ax2.set_ylabel("True Positive Rate")
        ax2.legend(fontsize=8.5)
        fig.tight_layout()
        self._save_fig(fig, "task_b", "02_task_b_pr_roc_curves.png")

        # ---------------- Task C ----------------
        best_model_name = str(results_df.iloc[0]["Model"])
        y_prob_best = probabilities[best_model_name]
        thresholds = np.arange(0.10, 0.91, 0.05)
        cost_records = []
        for thresh in thresholds:
            preds = (y_prob_best >= thresh).astype(int)
            tn, fp, fn, tp = confusion_matrix(y_test, preds).ravel()
            total_cost = int((fn * self.COST_FN) + (fp * self.COST_FP) + (tp * self.COST_TP))
            cost_records.append(
                {
                    "Threshold": round(float(thresh), 2),
                    "TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn),
                    "Recall": round(float(tp / (tp + fn)), 4),
                    "Precision": round(float(tp / (tp + fp)), 4) if (tp + fp) > 0 else 0.0,
                    "Total_Cost_INR": total_cost,
                }
            )
        cost_df = pd.DataFrame(cost_records)
        optimal_row = cost_df.loc[cost_df["Total_Cost_INR"].idxmin()]
        default_row = cost_df.loc[cost_df["Threshold"] == 0.50].iloc[0]
        net_savings = int(default_row["Total_Cost_INR"] - optimal_row["Total_Cost_INR"])

        fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.7))
        axes[0].plot(cost_df["Threshold"], cost_df["Total_Cost_INR"] / 1000, marker="o", lw=2.2, color="#1B365D")
        axes[0].axvline(optimal_row["Threshold"], color="#E11D48", ls="--", lw=1.8, label=f"Optimal = {optimal_row['Threshold']:.2f} (INR {optimal_row['Total_Cost_INR']:,.0f})")
        axes[0].axvline(0.50, color="gray", ls=":", lw=1.6, label=f"Default = 0.50 (INR {default_row['Total_Cost_INR']:,.0f})")
        axes[0].set_title(f"Task C: Operational Cost vs. Threshold ({best_model_name})")
        axes[0].set_xlabel("Decision Threshold")
        axes[0].set_ylabel("Total Cost (Thousands INR)")
        axes[0].legend(fontsize=8.3)
        opt_cm = confusion_matrix(y_test, (y_prob_best >= optimal_row["Threshold"]).astype(int))
        sns.heatmap(opt_cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=axes[1], annot_kws={"size": 11, "weight": "bold"})
        axes[1].set_title(f"Task C: Optimal Confusion Matrix (Threshold = {optimal_row['Threshold']:.2f})")
        axes[1].set_xlabel("Predicted")
        axes[1].set_ylabel("Actual")
        axes[1].set_xticklabels(["No Fail (0)", "Fail (1)"])
        axes[1].set_yticklabels(["No Fail (0)", "Fail (1)"], rotation=0)
        fig.tight_layout()
        self._save_fig(fig, "task_c", "03_task_c_cost_optimization.png")

        # ---------------- Task D ----------------
        best_pipe = models[best_model_name]
        ohe_cols = list(best_pipe.named_steps["prep"].named_transformers_["cat"].named_steps["onehot"].get_feature_names_out(["Type"]))
        all_feature_names = numeric_features + ohe_cols
        importances = pd.Series(best_pipe.named_steps["clf"].feature_importances_, index=all_feature_names).sort_values(ascending=False)

        fig, ax = plt.subplots(figsize=(9.5, 4.4))
        imp_s = importances.sort_values()
        bars = ax.barh(imp_s.index, imp_s.values, color="#0F766E")
        ax.set_title(f"Task D: {best_model_name} Feature Importances (with Domain Features)")
        ax.set_xlabel("Importance Score")
        ax.set_xlim(0, imp_s.max() * 1.18)
        for b, v in zip(bars, imp_s.values):
            ax.text(b.get_width() + 0.005, b.get_y() + b.get_height() / 2, f"{v:.4f}", va="center", fontsize=8.5)
        fig.tight_layout()
        self._save_fig(fig, "task_d", "04_task_d_feature_importances.png")

        # ---------------- Part 2 Q1 & Q2 ----------------
        raw_iot = pd.DataFrame(
            [
                (1, "e201", "M1", "10:00", 301.15, "K"),
                (2, "e202", "M2", "10:01", 85.0, "C"),
                (3, "e202", "M2", "10:01", 85.0, "C"),
                (4, "e203", "M9", "10:02", 45.0, "C"),
                (5, "e204", "M1", "10:03", 403.15, "K"),
                (6, "e205", "M2", None, 62.0, "C"),
            ],
            columns=["Raw_Row", "Event_ID", "Machine_ID", "Time_UTC", "Raw_Temp", "Unit"],
        )
        asset_reg = {"M1": ("Assembly", "High"), "M2": ("Packaging", "Routine")}
        seen, checked_rows, dup_rows, quar_rows = set(), [], [], []
        for _, r in raw_iot.iterrows():
            if r["Event_ID"] in seen:
                dup_rows.append((int(r["Raw_Row"]), r["Event_ID"], "Network retry duplicate of Raw Row 2"))
                continue
            seen.add(r["Event_ID"])
            if r["Machine_ID"] not in asset_reg:
                quar_rows.append((r["Event_ID"], f"Unknown machine {r['Machine_ID']} not in Asset Register"))
                continue
            if pd.isna(r["Time_UTC"]) or pd.isna(r["Raw_Temp"]):
                quar_rows.append((r["Event_ID"], "Missing Time UTC violates completeness rule"))
                continue
            tc = round(float(r["Raw_Temp"]) - 273.15, 2) if r["Unit"] == "K" else float(r["Raw_Temp"])
            if not (20.0 <= tc <= 120.0):
                quar_rows.append((r["Event_ID"], f"Converted temp {tc}°C outside [20, 120]°C"))
                continue
            loc, prio = asset_reg[r["Machine_ID"]]
            checked_rows.append({"Event_ID": r["Event_ID"], "Machine_ID": r["Machine_ID"], "Time_UTC": r["Time_UTC"], "Temp_C": tc, "Location": loc, "Priority": prio})
        checked_df = pd.DataFrame(checked_rows)

        N, actual_fail, actual_ok = 2000, 68, 1932
        tn_q2, fp_q2, fn_q2, tp_q2 = 1879, 53, 12, 56
        dummy_acc = actual_ok / N
        xgb_acc_q2 = (tn_q2 + tp_q2) / N
        xgb_prec_q2 = tp_q2 / (tp_q2 + fp_q2)
        xgb_rec_q2 = tp_q2 / (tp_q2 + fn_q2)
        xgb_f1_q2 = (2 * tp_q2) / (2 * tp_q2 + fp_q2 + fn_q2)
        rf_tp_q2 = round(0.426 * actual_fail)
        rf_fn_q2 = actual_fail - rf_tp_q2

        fig, ax = plt.subplots(figsize=(8.8, 4.0))
        metrics_names = ["Accuracy", "Precision", "Recall", "F1-Score"]
        xgb_vals = [xgb_acc_q2, xgb_prec_q2, xgb_rec_q2, xgb_f1_q2]
        rf_vals = [(1932 - 3 + rf_tp_q2) / 2000, 0.935, 0.426, 2 * 0.935 * 0.426 / (0.935 + 0.426)]
        x_idx = np.arange(len(metrics_names))
        w = 0.34
        b1 = ax.bar(x_idx - w / 2, xgb_vals, w, label="XGBoost (Deploy: Catches 56/68)", color="#0D9488")
        b2 = ax.bar(x_idx + w / 2, rf_vals, w, label="Random Forest (Catches 29/68)", color="#64748B")
        ax.set_xticks(x_idx)
        ax.set_xticklabels(metrics_names)
        ax.set_ylim(0, 1.12)
        ax.set_title("Part 2 Q2: Accuracy Trap & Recall Trade-Off (N=2,000, 68 Failures)")
        ax.legend(fontsize=8.5)
        for bar in list(b1) + list(b2):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02, f"{bar.get_height():.3f}", ha="center", fontsize=8.2)
        fig.tight_layout()
        self._save_fig(fig, "part2_q2", "05_part2_q2_tradeoff.png")

        return {
            "metadata": self.metadata,
            "figures": dict(self.figures),
            "task_a": {
                "X_train_head": X_train.head(5).round(2),
                "train_shape": X_train.shape,
                "test_shape": X_test.shape,
                "train_fail_rate": float(y_train.mean()),
                "test_fail_rate": float(y_test.mean()),
                "pos_weight": pos_weight,
            },
            "task_b": {"results_df": results_df},
            "task_c": {
                "best_model_name": best_model_name,
                "cost_df": cost_df,
                "optimal_threshold": float(optimal_row["Threshold"]),
                "optimal_cost": int(optimal_row["Total_Cost_INR"]),
                "default_cost": int(default_row["Total_Cost_INR"]),
                "net_savings": net_savings,
            },
            "task_d": {"importances": importances},
            "part2": {
                "checked_df": checked_df,
                "duplicates": dup_rows,
                "quarantined": quar_rows,
                "dummy_acc": dummy_acc,
                "xgb_acc": xgb_acc_q2,
                "xgb_prec": xgb_prec_q2,
                "xgb_rec": xgb_rec_q2,
                "xgb_f1": xgb_f1_q2,
                "rf_tp": rf_tp_q2,
                "rf_fn": rf_fn_q2,
            },
            "environment": {
                "python": sys.version.split()[0],
                "platform": platform.platform(),
                "pandas": pd.__version__,
                "numpy": np.__version__,
            },
        }
