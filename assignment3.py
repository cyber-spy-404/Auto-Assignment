"""Assignment 3 Pipeline: Boosting Classifiers & Voting Ensembles.

Executes complete Tasks (a)-(j) on the UCI Sonar dataset (208 samples x 61 cols):
Reference notebook boosting sweeps, Sonar EDA & train/test split verification,
reproduced individual classifiers (LR, KNN k=10, SVC), AdaBoost & Gradient Boosting,
Hard & Soft Voting (Original & +GB Modified), leak-free 5-fold Train-CV Weighted
Soft Voting, consolidated 11-model ranked table, ROC-AUC curves, 10-fold CV
boxplots, deviance loss convergence, and Top 15 acoustic frequency importances.
"""

import os
import inspect
import logging
from typing import Dict, Any, List
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import (
    AdaBoostClassifier, GradientBoostingClassifier, VotingClassifier
)
from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support, roc_curve, auc, confusion_matrix
)

logger = logging.getLogger("Assignment3")


class Assignment3Pipeline:
    """End-to-end execution of Assignment 3 tasks (a) through (j)."""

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
        })

    def execute(self, df_sonar: pd.DataFrame) -> Dict[str, Any]:
        """Runs complete Assignment 3 Tasks (a)-(j) and generates all diagnostic plots."""
        logger.info("Executing Assignment 3: Boosting and Voting Ensembles (Tasks a-j) on Sonar data...")
        results = {}

        feature_cols = [c for c in df_sonar.columns if c != "Class"]
        X = df_sonar[feature_cols].values.astype(float)
        y = np.where(df_sonar["Class"].astype(str).str.strip().str.upper() == "M", 1, 0)

        n_mines = int(np.sum(y == 1))
        n_rocks = int(np.sum(y == 0))

        # Split matching Voting Classifiers notebook (75/25 -> 156 train / 52 test)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42, stratify=y
        )

        # -------------------------------------------------------------------
        # Task (b): Sonar Dataset Selection & Exploratory Data Analysis
        # -------------------------------------------------------------------
        results["eda"] = {
            "n_samples": int(len(df_sonar)),
            "n_features": int(len(feature_cols)),
            "mines": n_mines,
            "rocks": n_rocks,
            "null_count": int(df_sonar.isnull().sum().sum()),
            "duplicate_count": int(df_sonar.duplicated().sum()),
            "n_train": int(len(y_train)),
            "n_test": int(len(y_test)),
            "train_mines": int(np.sum(y_train == 1)),
            "train_rocks": int(np.sum(y_train == 0)),
            "test_mines": int(np.sum(y_test == 1)),
            "test_rocks": int(np.sum(y_test == 0)),
        }
        results["class_balance"] = {"mines": n_mines, "rocks": n_rocks, "total": len(y)}

        fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8))
        b_cnt = axes[0].bar(["Mine ('M')", "Rock ('R')"], [n_mines, n_rocks], color=["#DC2626", "#2563EB"], width=0.5)
        for b, v in zip(b_cnt, [n_mines, n_rocks]):
            axes[0].text(b.get_x() + b.get_width()/2, v + 2, f"{v} ({v/len(y)*100:.1f}%)", ha="center", fontweight="bold")
        axes[0].set_title("Task (b): Sonar Dataset Class Distribution (n=208)", fontweight="bold", color="#1B365D")
        axes[0].set_ylabel("Sample Count")
        axes[0].set_ylim(0, max(n_mines, n_rocks) * 1.18)

        # Mean ± Std Spectral Energy across 60 bands
        bands = np.arange(1, len(feature_cols) + 1)
        X_m = X[y == 1]
        X_r = X[y == 0]
        m_mean, m_std = X_m.mean(axis=0), X_m.std(axis=0)
        r_mean, r_std = X_r.mean(axis=0), X_r.std(axis=0)
        axes[1].plot(bands, m_mean, color="#DC2626", linewidth=2, label="Mines ('M') Mean Energy")
        axes[1].fill_between(bands, m_mean - m_std, m_mean + m_std, color="#FCA5A5", alpha=0.25)
        axes[1].plot(bands, r_mean, color="#2563EB", linewidth=2, label="Rocks ('R') Mean Energy")
        axes[1].fill_between(bands, r_mean - r_std, r_mean + r_std, color="#93C5FD", alpha=0.25)
        axes[1].set_title("Sonar Acoustic Signature Profile Across 60 Frequency Bands", fontweight="bold", color="#1B365D")
        axes[1].set_xlabel("Frequency Band Index (1 to 60)")
        axes[1].set_ylabel("Normalized Energy Return")
        axes[1].legend(loc="upper right", fontsize=9)

        eda_path = os.path.join(self.fig_dir, "assign3_eda.png")
        fig.savefig(eda_path, dpi=300)
        plt.close(fig)
        results["fig_eda"] = eda_path

        # Version-safe AdaBoost param
        ada_param = "estimator" if "estimator" in inspect.signature(AdaBoostClassifier.__init__).parameters else "base_estimator"

        # -------------------------------------------------------------------
        # Task (a): Reference Boosting Notebook Parameter Sensitivity Sweeps
        # -------------------------------------------------------------------
        lr_grid = [0.05, 0.1, 0.25, 0.5, 1.0]
        ada_lr_accs = []
        for lr_val in lr_grid:
            m_ada = make_pipeline(
                StandardScaler(),
                AdaBoostClassifier(**{ada_param: DecisionTreeClassifier(max_depth=1, random_state=42),
                                      "n_estimators": 200, "learning_rate": lr_val, "random_state": 42})
            ).fit(X_train, y_train)
            ada_lr_accs.append(float(accuracy_score(y_test, m_ada.predict(X_test))))

        depth_grid = [1, 2, 3, 4, 5]
        gb_depth_accs = []
        for d_val in depth_grid:
            m_gb_d = make_pipeline(
                StandardScaler(),
                GradientBoostingClassifier(n_estimators=100, learning_rate=0.25, max_depth=d_val, random_state=42)
            ).fit(X_train, y_train)
            gb_depth_accs.append(float(accuracy_score(y_test, m_gb_d.predict(X_test))))

        est_grid = [10, 25, 50, 100, 150, 200]
        gb_est_accs = []
        for e_val in est_grid:
            m_gb_e = make_pipeline(
                StandardScaler(),
                GradientBoostingClassifier(n_estimators=e_val, learning_rate=0.5, max_depth=3, random_state=42)
            ).fit(X_train, y_train)
            gb_est_accs.append(float(accuracy_score(y_test, m_gb_e.predict(X_test))))

        fig, axes = plt.subplots(1, 3, figsize=(15, 4.3))
        axes[0].plot(lr_grid, ada_lr_accs, "o-", color="#D97706", linewidth=2)
        axes[0].set_title("Ref Sweep: AdaBoost Learning Rate", fontweight="bold", color="#1B365D")
        axes[0].set_xlabel("learning_rate")
        axes[0].set_ylabel("Test Accuracy")
        axes[0].set_ylim(0.70, 0.98)

        axes[1].plot(depth_grid, gb_depth_accs, "s-", color="#DC2626", linewidth=2)
        axes[1].set_title("Ref Sweep: Gradient Boosting Depth", fontweight="bold", color="#1B365D")
        axes[1].set_xlabel("max_depth")
        axes[1].set_xticks(depth_grid)
        axes[1].set_ylim(0.70, 0.98)

        axes[2].plot(est_grid, gb_est_accs, "^-", color="#0F766E", linewidth=2)
        axes[2].set_title("Ref Sweep: Gradient Boosting Stages", fontweight="bold", color="#1B365D")
        axes[2].set_xlabel("n_estimators")
        axes[2].set_xticks(est_grid)
        axes[2].set_ylim(0.70, 0.98)

        sweep_fig = os.path.join(self.fig_dir, "assign3_ref_sweeps.png")
        fig.savefig(sweep_fig, dpi=300)
        plt.close(fig)
        results["ref_sweeps"] = {
            "ada_peak_lr": lr_grid[int(np.argmax(ada_lr_accs))],
            "ada_peak_acc": float(max(ada_lr_accs)),
            "gb_peak_depth": depth_grid[int(np.argmax(gb_depth_accs))],
            "gb_peak_depth_acc": float(max(gb_depth_accs)),
            "gb_peak_est_acc": float(max(gb_est_accs)),
            "fig_sweeps": sweep_fig,
        }

        # -------------------------------------------------------------------
        # Tasks (c)-(g): Build All 11 Classifiers (Individual, Boosting & Voting)
        # -------------------------------------------------------------------
        lr_pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42))
        knn_pipe = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=10))

        # Replace deprecated SVC(probability=True) in sklearn 1.9+ with version-safe CalibratedClassifierCV
        cal_params = inspect.signature(CalibratedClassifierCV.__init__).parameters
        cal_est_param = "estimator" if "estimator" in cal_params else "base_estimator"
        cal_kwargs = {
            cal_est_param: SVC(gamma="auto", random_state=42),
            "cv": 5,
        }
        if "ensemble" in cal_params:
            cal_kwargs["ensemble"] = False
        svc_pipe = make_pipeline(StandardScaler(), CalibratedClassifierCV(**cal_kwargs))

        ada_pipe = make_pipeline(
            StandardScaler(),
            AdaBoostClassifier(**{ada_param: DecisionTreeClassifier(max_depth=1, random_state=42),
                                  "n_estimators": 200, "learning_rate": 0.5, "random_state": 42})
        )
        gb_core = GradientBoostingClassifier(n_estimators=200, learning_rate=0.5, max_depth=3, random_state=42)
        gb_pipe = make_pipeline(StandardScaler(), gb_core)

        orig_estimators = [("lr", lr_pipe), ("knn", knn_pipe), ("svc", svc_pipe)]
        mod_estimators = [("lr", lr_pipe), ("knn", knn_pipe), ("svc", svc_pipe), ("gb", gb_pipe)]

        vh_orig = VotingClassifier(estimators=orig_estimators, voting="hard")
        vs_orig = VotingClassifier(estimators=orig_estimators, voting="soft")
        vh_mod = VotingClassifier(estimators=mod_estimators, voting="hard")
        vs_mod = VotingClassifier(estimators=mod_estimators, voting="soft")

        # Task (g): Leak-Free 5-Fold Train-CV Weights (strictly on X_train)
        cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        cv_train_scores = {}
        for k_name, est in [("lr", lr_pipe), ("knn", knn_pipe), ("svc", svc_pipe), ("gb", gb_pipe)]:
            sc = cross_val_score(est, X_train, y_train, cv=cv5, scoring="accuracy")
            cv_train_scores[k_name] = {"mean": float(sc.mean()), "std": float(sc.std())}

        raw_w3 = np.array([cv_train_scores[k]["mean"] for k in ["lr", "knn", "svc"]])
        weights_orig3 = (raw_w3 / raw_w3.sum()).round(4).tolist()

        raw_w4 = np.array([cv_train_scores[k]["mean"] for k in ["lr", "knn", "svc", "gb"]])
        weights_mod4 = (raw_w4 / raw_w4.sum()).round(4).tolist()

        vs_weighted_orig = VotingClassifier(estimators=orig_estimators, voting="soft", weights=weights_orig3)
        vs_weighted_mod = VotingClassifier(estimators=mod_estimators, voting="soft", weights=weights_mod4)

        results["weighted_voting_cv"] = {
            "train_cv_scores": cv_train_scores,
            "weights_orig3": weights_orig3,
            "weights_mod4": weights_mod4,
        }

        all_models = {
            "Logistic Regression (Task c)": lr_pipe,
            "KNN (k=10) (Task c)": knn_pipe,
            "SVC (gamma=auto) (Task c)": svc_pipe,
            "AdaBoost (n=200, lr=0.5) (Task d)": ada_pipe,
            "Gradient Boosting (n=200, depth=3) (Task d)": gb_pipe,
            "Hard Voting (Orig: LR+KNN+SVC) (Task e)": vh_orig,
            "Soft Voting (Orig: LR+KNN+SVC) (Task e)": vs_orig,
            "Hard Voting (+GB) (Task f)": vh_mod,
            "Soft Voting (+GB) (Task f)": vs_mod,
            "Weighted Soft Voting (Orig 3) (Task g)": vs_weighted_orig,
            "Weighted Soft Voting (+GB) (Task g)": vs_weighted_mod,
        }

        model_metrics = {}
        roc_data = {}
        skf10 = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)
        cv_distributions = {}

        for name, model in all_models.items():
            model.fit(X_train, y_train)
            pred = model.predict(X_test)
            acc = float(accuracy_score(y_test, pred))
            p, r, f1, _ = precision_recall_fscore_support(y_test, pred, average="binary", pos_label=1, zero_division=0)
            cm_val = confusion_matrix(y_test, pred).tolist()

            cv_scores = cross_val_score(model, X, y, cv=skf10, scoring="accuracy")
            cv_distributions[name.split(" (Task")[0]] = cv_scores

            roc_auc_val = None
            if hasattr(model, "predict_proba"):
                try:
                    prob = model.predict_proba(X_test)[:, 1]
                    fpr, tpr, _ = roc_curve(y_test, prob)
                    roc_auc_val = float(auc(fpr, tpr))
                    roc_data[name.split(" (Task")[0]] = (fpr, tpr, roc_auc_val)
                except Exception:
                    roc_auc_val = None

            model_metrics[name] = {
                "short_name": name.split(" (Task")[0],
                "test_accuracy": acc,
                "precision": float(p),
                "recall": float(r),
                "f1_score": float(f1),
                "roc_auc": roc_auc_val if roc_auc_val is not None else 0.0,
                "roc_auc_display": f"{roc_auc_val:.4f}" if roc_auc_val is not None else "N/A",
                "cv_mean": float(np.mean(cv_scores)),
                "cv_std": float(np.std(cv_scores)),
                "cm": cm_val,
            }

        results["model_metrics"] = model_metrics

        # Task (h) Ranked Comparison List
        ranked = sorted(
            model_metrics.items(),
            key=lambda kv: (kv[1]["test_accuracy"], kv[1]["roc_auc"], kv[1]["f1_score"]),
            reverse=True,
        )
        results["ranked_models"] = [
            {"rank": i + 1, "name": k, **v} for i, (k, v) in enumerate(ranked)
        ]

        # Task (j): Outperformance Summary Metrics
        base_ind_names = ["Logistic Regression (Task c)", "KNN (k=10) (Task c)", "SVC (gamma=auto) (Task c)"]
        best_base = max((model_metrics[n] for n in base_ind_names), key=lambda m: m["test_accuracy"])
        gb_stat = model_metrics["Gradient Boosting (n=200, depth=3) (Task d)"]
        ens_names = [k for k in model_metrics if "Voting" in k]
        best_ens = max((model_metrics[n] for n in ens_names), key=lambda m: (m["test_accuracy"], m["roc_auc"]))
        results["outperformance"] = {
            "best_base": best_base,
            "gradient_boosting": gb_stat,
            "best_ensemble": best_ens,
            "acc_gain_over_base_pp": float((best_ens["test_accuracy"] - best_base["test_accuracy"]) * 100.0),
            "auc_diff_over_gb": float(best_ens["roc_auc"] - gb_stat["roc_auc"]),
        }

        # -------------------------------------------------------------------
        # Visualizations (Tasks h & i)
        # -------------------------------------------------------------------
        # 1. Consolidated 11-Model Bar Comparison Chart
        fig, ax = plt.subplots(figsize=(11, 6))
        r_names = [m["short_name"] for m in results["ranked_models"]]
        r_accs = [m["test_accuracy"] for m in results["ranked_models"]]
        r_f1s = [m["f1_score"] for m in results["ranked_models"]]
        y_pos = np.arange(len(r_names))
        bar_h = 0.36
        ax.barh(y_pos - bar_h/2, r_accs, height=bar_h, color="#1D4ED8", label="Test Accuracy")
        ax.barh(y_pos + bar_h/2, r_f1s, height=bar_h, color="#0F766E", label="F1-Score")
        for idx_r, v in enumerate(r_accs):
            ax.text(v + 0.005, idx_r - bar_h/2, f"{v:.4f}", va="center", fontsize=8.5, fontweight="bold")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(r_names, fontsize=9.5)
        ax.invert_yaxis()
        ax.set_xlim(0.55, 1.05)
        ax.set_xlabel("Score (Test Partition n = 52)", fontweight="bold")
        ax.set_title("Tasks (h)–(i): Ranked Test Accuracy & F1-Score Across All 11 Classifiers", fontweight="bold", color="#1B365D")
        ax.legend(loc="lower right")
        bar_cmp_path = os.path.join(self.fig_dir, "assign3_model_bar_comparison.png")
        fig.savefig(bar_cmp_path, dpi=300)
        plt.close(fig)
        results["fig_bar_comparison"] = bar_cmp_path

        # 2. Multi-Model ROC-AUC Curves
        fig, ax = plt.subplots(figsize=(8.5, 6.5))
        palette = ["#2563EB", "#0F766E", "#D97706", "#DC2626", "#7C3AED", "#059669", "#DB2777", "#0284C7", "#4F46E5"]
        for idx, (name, (fpr, tpr, roc_auc_val)) in enumerate(roc_data.items()):
            ax.plot(fpr, tpr, label=f"{name} (AUC = {roc_auc_val:.3f})", color=palette[idx % len(palette)], linewidth=1.9)
        ax.plot([0, 1], [0, 1], "k--", linewidth=1.4, label="Random Chance (AUC = 0.500)")
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel("False Positive Rate (1 - Specificity)", fontweight="bold")
        ax.set_ylabel("True Positive Rate (Sensitivity)", fontweight="bold")
        ax.set_title("Multi-Model ROC-AUC Discrimination (Sonar Mines vs Rocks)", fontweight="bold", color="#1B365D", pad=12)
        ax.legend(loc="lower right", frameon=True, fontsize=8)
        roc_path = os.path.join(self.fig_dir, "assign3_roc_comparison.png")
        fig.savefig(roc_path, dpi=300)
        plt.close(fig)
        results["fig_roc"] = roc_path

        # 3. 10-Fold Stratified Cross-Validation Accuracy Distributions
        fig, ax = plt.subplots(figsize=(11.5, 5.5))
        cv_df = pd.DataFrame(cv_distributions)
        ax.boxplot([cv_df[col] for col in cv_df.columns],
                   patch_artist=True,
                   boxprops=dict(facecolor="#DBEAFE", color="#1E40AF"),
                   medianprops=dict(color="#DC2626", linewidth=2),
                   whiskerprops=dict(color="#1E40AF"),
                   capprops=dict(color="#1E40AF"))
        ax.set_title("10-Fold Stratified Cross-Validation Accuracy Distributions (All 11 Models)", fontweight="bold", color="#1B365D", pad=12)
        ax.set_ylabel("Cross-Validation Accuracy Score", fontweight="bold")
        ax.set_xticks(range(1, len(cv_df.columns) + 1))
        ax.set_xticklabels(list(cv_df.columns), rotation=25, ha="right", fontsize=9)
        ax.set_ylim(0.50, 1.02)
        cv_path = os.path.join(self.fig_dir, "assign3_cv_boxplots.png")
        fig.savefig(cv_path, dpi=300)
        plt.close(fig)
        results["fig_cv_boxplots"] = cv_path

        # 4. Gradient Boosting Deviance Loss Curve
        scaler_vis = StandardScaler()
        X_tr_sc = scaler_vis.fit_transform(X_train)
        gb_vis = GradientBoostingClassifier(n_estimators=200, learning_rate=0.5, max_depth=3, random_state=42).fit(X_tr_sc, y_train)
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.plot(range(1, len(gb_vis.train_score_) + 1), gb_vis.train_score_, color="#DC2626", linewidth=2, label="Training Deviance Loss")
        ax.set_title("Gradient Boosting Training Deviance Convergence (200 Stages)", fontweight="bold", color="#1B365D", pad=12)
        ax.set_xlabel("Boosting Iterations / Trees", fontweight="bold")
        ax.set_ylabel("Deviance Loss", fontweight="bold")
        ax.legend(loc="upper right")
        loss_path = os.path.join(self.fig_dir, "assign3_boosting_loss.png")
        fig.savefig(loss_path, dpi=300)
        plt.close(fig)
        results["fig_loss"] = loss_path

        # 5. Top 15 Acoustic Frequency Bands
        gb_importances = gb_vis.feature_importances_
        sorted_idx = np.argsort(gb_importances)[::-1][:15]
        top_features = [feature_cols[i] for i in sorted_idx]
        top_importances = gb_importances[sorted_idx]

        fig, ax = plt.subplots(figsize=(9, 5.8))
        colors = sns.color_palette("flare", n_colors=15)
        ax.barh(range(len(top_features)), top_importances, color=colors, edgecolor="#CBD5E1")
        ax.set_yticks(range(len(top_features)))
        ax.set_yticklabels(top_features)
        ax.invert_yaxis()
        ax.set_xlabel("Gini Feature Importance Weight", fontweight="bold")
        ax.set_title("Top 15 Acoustic Frequency Bands Discriminating Mines vs Rocks", fontweight="bold", color="#1B365D", pad=12)
        fi_path = os.path.join(self.fig_dir, "assign3_feature_importance_top15.png")
        fig.savefig(fi_path, dpi=300)
        plt.close(fig)
        results["fig_features"] = fi_path
        results["top_features"] = {k: float(v) for k, v in zip(top_features, top_importances)}

        return results
