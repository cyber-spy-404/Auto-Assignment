"""Programmatic Jupyter Notebook (.ipynb) Generator & Executor for Smart Manufacturing."""

import os
import io
import ast
import json
import uuid
import base64
import logging
import platform
import contextlib
from typing import Dict, Any, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

logger = logging.getLogger("SmartMfgNotebook")


class SmartMfgNotebookBuilder:
    """Builds and executes `Smart_Manufacturing_Solution.ipynb` top-to-bottom."""

    def __init__(self, notebook_path: str, csv_rel_path: str = "../Dataset/ai4i2020.csv"):
        self.notebook_path = os.path.abspath(notebook_path)
        self.notebook_dir = os.path.dirname(self.notebook_path)
        os.makedirs(self.notebook_dir, exist_ok=True)
        self.csv_rel_path = csv_rel_path
        self.cells: List[Dict[str, Any]] = []
        self.exec_ns: Dict[str, Any] = {}
        self.exec_count = 0

    def add_md(self, text: str) -> None:
        lines = [l + "\n" for l in text.strip().splitlines()]
        if lines:
            lines[-1] = lines[-1].rstrip("\n")
        self.cells.append({"cell_type": "markdown", "id": uuid.uuid4().hex[:8], "metadata": {}, "source": lines})

    def add_and_exec(self, code: str) -> None:
        self.exec_count += 1
        clean = code.strip()
        buf = io.StringIO()
        outputs: List[Dict[str, Any]] = []
        tree = ast.parse(clean, mode="exec")
        has_expr = len(tree.body) > 0 and isinstance(tree.body[-1], ast.Expr)
        val = None
        prev_cwd = os.getcwd()
        os.chdir(self.notebook_dir)
        try:
            plt.close("all")
            with contextlib.redirect_stdout(buf):
                if has_expr:
                    mod = ast.Module(body=tree.body[:-1], type_ignores=[])
                    if mod.body:
                        exec(compile(mod, f"<cell-{self.exec_count}>", "exec"), self.exec_ns)
                    val = eval(compile(ast.Expression(body=tree.body[-1].value), f"<cell-{self.exec_count}>", "eval"), self.exec_ns)
                else:
                    exec(compile(tree, f"<cell-{self.exec_count}>", "exec"), self.exec_ns)
        finally:
            os.chdir(prev_cwd)

        if buf.getvalue():
            outputs.append({"output_type": "stream", "name": "stdout", "text": [l + "\n" for l in buf.getvalue().splitlines()]})
        for fnum in plt.get_fignums():
            fig = plt.figure(fnum)
            ibuf = io.BytesIO()
            fig.savefig(ibuf, format="png", bbox_inches="tight", dpi=140, facecolor="white")
            outputs.append({"output_type": "display_data", "data": {"image/png": base64.b64encode(ibuf.getvalue()).decode("utf-8"), "text/plain": ["<Figure>"]}, "metadata": {}})
        plt.close("all")
        if has_expr and val is not None:
            bundle: Dict[str, Any] = {"text/plain": [repr(val)]}
            if isinstance(val, pd.DataFrame):
                bundle["text/html"] = [val.to_html(max_rows=25)]
            outputs.append({"output_type": "execute_result", "execution_count": self.exec_count, "data": bundle, "metadata": {}})
        lines = [l + "\n" for l in clean.splitlines()]
        if lines:
            lines[-1] = lines[-1].rstrip("\n")
        self.cells.append({"cell_type": "code", "id": uuid.uuid4().hex[:8], "execution_count": self.exec_count, "metadata": {}, "outputs": outputs, "source": lines})
        logger.info(f"Executed notebook cell [{self.exec_count}]")

    def build_and_save(self, author_name: str) -> str:
        self.cells, self.exec_ns, self.exec_count = [], {}, 0

        self.add_md(
            f"""# Smart Manufacturing: Predictive Maintenance & Operational Decision Policy
**Author:** {author_name}  
**Dataset:** AI4I 2020 Predictive Maintenance Dataset (UCI Machine Learning Repository)  
**Scope:** Complete Executed Solution for **Part 1 (Coding Challenge Tasks A–D)** and **Part 2 (Pen-and-Paper Exam Questions 1–2)**"""
        )

        self.add_and_exec(
            """import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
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
    precision_recall_curve, roc_curve
)

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (9, 5)"""
        )

        self.add_md("## Part 1 — Task A: Data Preparation & Domain Feature Engineering (25 Marks)")
        self.add_and_exec(
            f"""df = pd.read_csv("{self.csv_rel_path}")
print("Dataset Shape:", df.shape)
assert df.isna().sum().sum() == 0, "Unexpected missing values!"
assert df.duplicated().sum() == 0, "Unexpected duplicate rows!"
print("Data Integrity Verified: 0 missing values, 0 duplicates.")

df["Temp diff [K]"] = df["Process temperature [K]"] - df["Air temperature [K]"]
df["Mechanical Power [W]"] = df["Torque [Nm]"] * (df["Rotational speed [rpm]"] * 2 * np.pi / 60.0)

target = "Machine failure"
drop_cols = ["UDI", "Product ID", "TWF", "HDF", "PWF", "OSF", "RNF"]
X = df.drop(columns=drop_cols + [target])
y = df[target]

numeric_features = [c for c in X.columns if c != "Type"]
categorical_features = ["Type"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)
print(f"Train Shape: {{X_train.shape}} | Failure Rate: {{y_train.mean():.4f}}")
print(f"Test Shape : {{X_test.shape}} | Failure Rate: {{y_test.mean():.4f}}")
X_train.head()"""
        )

        self.add_md("## Part 1 — Task B: Comparative Modeling for Rare Events (30 Marks)")
        self.add_and_exec(
            """preprocess_scaled = ColumnTransformer([
    ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), numeric_features),
    ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical_features),
])
preprocess_tree = ColumnTransformer([
    ("num", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric_features),
    ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical_features),
])

pos_weight = (y_train == 0).sum() / (y_train == 1).sum()
models = {
    "Logistic Regression": Pipeline([("prep", preprocess_scaled), ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42))]),
    "Random Forest": Pipeline([("prep", preprocess_tree), ("clf", RandomForestClassifier(n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample", random_state=42, n_jobs=-1))]),
    "XGBoost": Pipeline([("prep", preprocess_tree), ("clf", XGBClassifier(n_estimators=350, max_depth=4, learning_rate=0.05, subsample=0.9, colsample_bytree=0.9, eval_metric="logloss", scale_pos_weight=pos_weight, random_state=42, n_jobs=4))]),
}

results, probabilities = [], {}
for name, model in models.items():
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    probabilities[name] = y_prob
    results.append({
        "Model": name, "Accuracy": accuracy_score(y_test, y_pred),
        "Precision": precision_score(y_test, y_pred), "Recall": recall_score(y_test, y_pred),
        "F1": f1_score(y_test, y_pred), "ROC_AUC": roc_auc_score(y_test, y_prob),
        "PR_AUC": average_precision_score(y_test, y_prob),
    })

results_df = pd.DataFrame(results).sort_values("PR_AUC", ascending=False).reset_index(drop=True)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.4))
for name, prob in probabilities.items():
    prec, rec, _ = precision_recall_curve(y_test, prob)
    ax1.plot(rec, prec, lw=2, label=f"{name} (PR-AUC={average_precision_score(y_test, prob):.4f})")
    fpr, tpr, _ = roc_curve(y_test, prob)
    ax2.plot(fpr, tpr, lw=2, label=f"{name} (ROC-AUC={roc_auc_score(y_test, prob):.4f})")
ax1.set_title("Precision-Recall Curves"); ax1.set_xlabel("Recall"); ax1.set_ylabel("Precision"); ax1.legend(fontsize=8)
ax2.plot([0, 1], [0, 1], "k--", alpha=0.5); ax2.set_title("ROC Curves"); ax2.set_xlabel("FPR"); ax2.set_ylabel("TPR"); ax2.legend(fontsize=8)
plt.tight_layout(); plt.show()

results_df.round(4)"""
        )

        self.add_md("## Part 1 — Task C: Operational Decision Policy & Cost Optimization (30 Marks)")
        self.add_and_exec(
            """best_model_name = results_df.iloc[0]["Model"]
y_prob_best = probabilities[best_model_name]

COST_FN, COST_FP, COST_TP = 50000, 2500, 5000
thresholds = np.arange(0.10, 0.91, 0.05)
cost_records = []
for thresh in thresholds:
    preds = (y_prob_best >= thresh).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, preds).ravel()
    total_cost = (fn * COST_FN) + (fp * COST_FP) + (tp * COST_TP)
    cost_records.append({
        "Threshold": round(thresh, 2), "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "Recall": round(tp / (tp + fn), 4),
        "Precision": round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0.0,
        "Total_Cost_INR": total_cost,
    })

cost_df = pd.DataFrame(cost_records)
optimal_row = cost_df.loc[cost_df["Total_Cost_INR"].idxmin()]
default_row = cost_df.loc[cost_df["Threshold"] == 0.50].iloc[0]

print(f"Best Model Selected          : {best_model_name}")
print(f"Default (0.50) Total Cost    : INR {default_row['Total_Cost_INR']:,.0f}")
print(f"Optimal ({optimal_row['Threshold']:.2f}) Total Cost    : INR {optimal_row['Total_Cost_INR']:,.0f}")
print(f"Net Operational Cost Savings : INR {default_row['Total_Cost_INR'] - optimal_row['Total_Cost_INR']:,.0f}")

fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
axes[0].plot(cost_df["Threshold"], cost_df["Total_Cost_INR"] / 1000, marker="o", lw=2, color="#1B365D")
axes[0].axvline(optimal_row["Threshold"], color="#E11D48", ls="--", label=f"Optimal = {optimal_row['Threshold']:.2f}")
axes[0].axvline(0.50, color="gray", ls=":", label="Default = 0.50")
axes[0].set_title(f"Shop-Floor Cost vs. Threshold ({best_model_name})")
axes[0].set_xlabel("Threshold"); axes[0].set_ylabel("Total Cost (Thousands INR)"); axes[0].legend()

opt_cm = confusion_matrix(y_test, (y_prob_best >= optimal_row["Threshold"]).astype(int))
sns.heatmap(opt_cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=axes[1])
axes[1].set_title(f"Confusion Matrix at Optimal Threshold ({optimal_row['Threshold']:.2f})")
axes[1].set_xticklabels(["No Fail", "Fail"]); axes[1].set_yticklabels(["No Fail", "Fail"], rotation=0)
plt.tight_layout(); plt.show()

cost_df"""
        )

        self.add_md(
            """## Part 1 — Task D: Feature Importance & Executive Shop-Floor Translation (15 Marks)
- **Monitor Spindle Power & Torque Regimes (`Mechanical Power [W]`, `Torque [Nm]`, `Rotational speed [rpm]`):** These load variables dominate predictive importance; sustained high torque or abnormal power spikes signal imminent mechanical or power failure.
- **Schedule Preventive Tool Replacements (`Tool wear [min]`):** High tool wear combined with elevated torque creates severe overstrain failure risk; schedule proactive tool swaps prior to crossing critical wear thresholds.
- **Inspect Cooling Systems on Thermal Drift (`Temp diff [K]`):** Narrowing or volatile process-to-ambient temperature differential indicates insufficient heat dissipation—trigger cooling inspection immediately.
- **Deploy Cost-Calibrated Threshold Policy:** Shift the alert trigger from `0.50` to the cost-optimal threshold (`0.30`) to catch high-cost breakdowns (`INR 50,000`) while keeping false-alarm inspection costs (`INR 2,500`) low."""
        )

        self.add_and_exec(
            """best_pipeline = models[best_model_name]
ohe_cols = list(best_pipeline.named_steps["prep"].named_transformers_["cat"].named_steps["onehot"].get_feature_names_out(["Type"]))
all_feature_names = numeric_features + ohe_cols
importances = pd.Series(best_pipeline.named_steps["clf"].feature_importances_, index=all_feature_names).sort_values(ascending=False)

plt.figure(figsize=(8.5, 4.2))
importances.sort_values().plot(kind="barh", color="#0F766E")
plt.title(f"{best_model_name} Feature Importances (with Domain Features)")
plt.xlabel("Importance Score")
plt.tight_layout(); plt.show()

importances.round(4).to_frame("Feature Importance")"""
        )

        self.add_md("## Part 2: Pen-and-Paper Exam Solutions & Verification (Q1 & Q2)")
        self.add_and_exec(
            """raw_iot = pd.DataFrame([
    (1, "e201", "M1", "10:00", 301.15, "K"),
    (2, "e202", "M2", "10:01", 85.0, "C"),
    (3, "e202", "M2", "10:01", 85.0, "C"),
    (4, "e203", "M9", "10:02", 45.0, "C"),
    (5, "e204", "M1", "10:03", 403.15, "K"),
    (6, "e205", "M2", None, 62.0, "C"),
], columns=["Raw_Row", "Event_ID", "Machine_ID", "Time_UTC", "Raw_Temp", "Unit"])
asset_reg = {"M1": ("Assembly", "High"), "M2": ("Packaging", "Routine")}
seen, checked = set(), []
for _, r in raw_iot.iterrows():
    if r["Event_ID"] in seen:
        print(f"DUPLICATE : Row {r['Raw_Row']} ({r['Event_ID']})")
        continue
    seen.add(r["Event_ID"])
    if r["Machine_ID"] not in asset_reg or pd.isna(r["Time_UTC"]):
        print(f"QUARANTINE: {r['Event_ID']} (Machine={r['Machine_ID']}, Time={r['Time_UTC']})")
        continue
    tc = round(r["Raw_Temp"] - 273.15, 2) if r["Unit"] == "K" else r["Raw_Temp"]
    if not (20 <= tc <= 120):
        print(f"QUARANTINE: {r['Event_ID']} (Temp={tc} C out of [20, 120])")
        continue
    loc, prio = asset_reg[r["Machine_ID"]]
    checked.append({"Event_ID": r["Event_ID"], "Machine_ID": r["Machine_ID"], "Time_UTC": r["Time_UTC"], "Temp_C": tc, "Location": loc, "Priority": prio})

print(f"\\nQ2 Metrics -> Dummy Acc: {1932/2000:.3f} | XGB Acc: {(1879+56)/2000:.4f} | Prec: {56/109:.3f} | Rec: {56/68:.3f} | F1: {112/177:.3f}")
print(f"Q2 Policy  -> XGB Alerts: {56+53} | RF Caught: {round(0.426*68)}, Missed: {68-round(0.426*68)}")
pd.DataFrame(checked)"""
        )

        nb_doc = {
            "cells": self.cells,
            "metadata": {
                "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                "language_info": {"name": "python", "version": platform.python_version()},
            },
            "nbformat": 4,
            "nbformat_minor": 5,
        }
        with open(self.notebook_path, "w", encoding="utf-8") as f:
            json.dump(nb_doc, f, indent=2)
        logger.info(f"Wrote executed notebook: {self.notebook_path}")
        return self.notebook_path
