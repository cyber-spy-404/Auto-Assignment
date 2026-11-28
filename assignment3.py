"""Assignment 3 Pipeline: Boosting Classifiers & Voting Ensembles.

Executes binary classification on the Sonar dataset (Mines vs Rocks).
Trains and evaluates AdaBoost, Gradient Boosting, and Voting Classifiers (Hard & Soft).
Performs 10-fold Stratified Cross-Validation, ROC-AUC analysis, and acoustic frequency importance.
"""

import os
import inspect
import logging
from typing import Dict, Any, List, Tuple
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import (
    AdaBoostClassifier, GradientBoostingClassifier, RandomForestClassifier, VotingClassifier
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
        """Runs all Assignment 3 models, cross-validations, and diagnostic plots."""
        logger.info("Executing Assignment 3: Boosting and Voting Ensembles on Sonar data...")
        results = {}

        feature_cols = [c for c in df_sonar.columns if c != "Class"]
        X = df_sonar[feature_cols].values
        # Encode 'M' as 1 (Mine), 'R' as 0 (Rock)
        y = np.where(df_sonar["Class"].astype(str).str.strip().str.upper() == "M", 1, 0)

        n_mines = int(np.sum(y == 1))
        n_rocks = int(np.sum(y == 0))
        results["class_balance"] = {"mines": n_mines, "rocks": n_rocks, "total": len(y)}

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42, stratify=y
        )
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        X_scaled = scaler.transform(X)

        # 1. Base Classifiers
        lr = LogisticRegression(max_iter=1000, random_state=42)
        dt = DecisionTreeClassifier(max_depth=3, random_state=42)

        # 2. AdaBoost Classifier (version-safe without deprecated SAMME.R)
        ada_estimator_param = "estimator" if "estimator" in inspect.signature(AdaBoostClassifier.__init__).parameters else "base_estimator"
        ada_kwargs = {
            ada_estimator_param: DecisionTreeClassifier(max_depth=1, random_state=42),
            "n_estimators": 50,
            "learning_rate": 0.1,
            "random_state": 42,
        }
        ada = AdaBoostClassifier(**ada_kwargs)

        # 3. Gradient Boosting Classifier
        gb = GradientBoostingClassifier(
            n_estimators=100, learning_rate=0.1, max_depth=3, random_state=42
        )

        # 4. Random Forest Classifier
        rf = RandomForestClassifier(n_estimators=100, max_depth=4, random_state=42)

        # 5. Voting Classifiers: Hard & Soft
        estimators_list = [("lr", lr), ("rf", rf), ("gb", gb)]
        voting_hard = VotingClassifier(estimators=estimators_list, voting="hard")
        voting_soft = VotingClassifier(estimators=estimators_list, voting="soft")

        all_models = {
            "Logistic Regression": lr,
            "Decision Tree": dt,
            "AdaBoost (Stumps)": ada,
            "Gradient Boosting": gb,
            "Hard Voting Ensemble": voting_hard,
            "Soft Voting Ensemble": voting_soft,
        }

        # Fit models on training set and calculate test metrics
        model_metrics = {}
        roc_data = {}
        skf = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)
        cv_distributions = {}

        for name, model in all_models.items():
            model.fit(X_train_scaled, y_train)
            pred = model.predict(X_test_scaled)
            acc = accuracy_score(y_test, pred)
            p, r, f1, _ = precision_recall_fscore_support(y_test, pred, average="binary")

            # Cross validation
            cv_scores = cross_val_score(model, X_scaled, y, cv=skf, scoring="accuracy")
            cv_distributions[name] = cv_scores

            # ROC Curve (if probability estimation is supported)
            roc_auc_val = 0.0
            if hasattr(model, "predict_proba"):
                prob = model.predict_proba(X_test_scaled)[:, 1]
                fpr, tpr, _ = roc_curve(y_test, prob)
                roc_auc_val = auc(fpr, tpr)
                roc_data[name] = (fpr, tpr, roc_auc_val)
            elif hasattr(model, "decision_function"):
                prob = model.decision_function(X_test_scaled)
                fpr, tpr, _ = roc_curve(y_test, prob)
                roc_auc_val = auc(fpr, tpr)
                roc_data[name] = (fpr, tpr, roc_auc_val)

            model_metrics[name] = {
                "test_accuracy": acc,
                "precision": p,
                "recall": r,
                "f1_score": f1,
                "roc_auc": roc_auc_val,
                "cv_mean": float(np.mean(cv_scores)),
                "cv_std": float(np.std(cv_scores)),
            }

        results["model_metrics"] = model_metrics

        # 6. ROC Curves Comparison Plot
        fig, ax = plt.subplots(figsize=(8, 6.5))
        palette = ["#2563EB", "#0F766E", "#D97706", "#DC2626", "#7C3AED", "#059669"]
        for idx, (name, (fpr, tpr, roc_auc_val)) in enumerate(roc_data.items()):
            color = palette[idx % len(palette)]
            ax.plot(fpr, tpr, label=f"{name} (AUC = {roc_auc_val:.3f})", color=color, linewidth=2)

        ax.plot([0, 1], [0, 1], "k--", linewidth=1.5, label="Random Chance (AUC = 0.500)")
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel("False Positive Rate (1 - Specificity)", fontweight="bold")
        ax.set_ylabel("True Positive Rate (Sensitivity)", fontweight="bold")
        ax.set_title("Multi-Model ROC-AUC Discrimination (Sonar Mines vs Rocks)",
                     fontweight="bold", color="#1B365D", pad=12)
        ax.legend(loc="lower right", frameon=True)
        roc_path = os.path.join(self.fig_dir, "assign3_roc_comparison.png")
        fig.savefig(roc_path, dpi=300)
        plt.close(fig)
        results["fig_roc"] = roc_path

        # 7. 10-Fold Cross-Validation Performance Boxplots
        fig, ax = plt.subplots(figsize=(10, 5.5))
        cv_df = pd.DataFrame(cv_distributions)
        box = ax.boxplot([cv_df[col] for col in cv_df.columns],
                         patch_artist=True,
                         boxprops=dict(facecolor="#DBEAFE", color="#1E40AF"),
                         medianprops=dict(color="#DC2626", linewidth=2),
                         whiskerprops=dict(color="#1E40AF"),
                         capprops=dict(color="#1E40AF"))
        ax.set_title("10-Fold Stratified Cross-Validation Accuracy Distributions",
                     fontweight="bold", color="#1B365D", pad=12)
        ax.set_ylabel("Cross-Validation Accuracy Score", fontweight="bold")
        ax.set_xticks(range(1, len(cv_df.columns) + 1))
        ax.set_xticklabels(list(cv_df.columns), rotation=18, ha="right")
        ax.set_ylim(0.55, 1.02)
        cv_path = os.path.join(self.fig_dir, "assign3_cv_boxplots.png")
        fig.savefig(cv_path, dpi=300)
        plt.close(fig)
        results["fig_cv_boxplots"] = cv_path

        # 8. Gradient Boosting Loss Convergence Curve
        fig, ax = plt.subplots(figsize=(8, 4.5))
        gb_stages = range(1, len(gb.train_score_) + 1)
        ax.plot(gb_stages, gb.train_score_, color="#DC2626", linewidth=2, label="Training Deviance Loss")
        ax.set_title("Gradient Boosting Training Deviance Convergence", fontweight="bold", color="#1B365D", pad=12)
        ax.set_xlabel("Boosting Iterations / Trees", fontweight="bold")
        ax.set_ylabel("Deviance Loss", fontweight="bold")
        ax.legend(loc="upper right")
        loss_path = os.path.join(self.fig_dir, "assign3_boosting_loss.png")
        fig.savefig(loss_path, dpi=300)
        plt.close(fig)
        results["fig_loss"] = loss_path

        # 9. Top 15 Acoustic Frequency Features (Gradient Boosting)
        gb_importances = gb.feature_importances_
        sorted_idx = np.argsort(gb_importances)[::-1][:15]
        top_features = [feature_cols[i] for i in sorted_idx]
        top_importances = gb_importances[sorted_idx]

        fig, ax = plt.subplots(figsize=(9, 6))
        colors = sns.color_palette("flare", n_colors=15)
        ax.barh(range(len(top_features)), top_importances, color=colors, edgecolor="#CBD5E1")
        ax.set_yticks(range(len(top_features)))
        ax.set_yticklabels(top_features)
        ax.invert_yaxis()
        ax.set_xlabel("Gini Feature Importance Weight", fontweight="bold")
        ax.set_title("Top 15 Acoustic Frequency Bands Discriminating Mines vs Rocks",
                     fontweight="bold", color="#1B365D", pad=12)
        fi_path = os.path.join(self.fig_dir, "assign3_feature_importance_top15.png")
        fig.savefig(fi_path, dpi=300)
        plt.close(fig)
        results["fig_features"] = fi_path
        results["top_features"] = dict(zip(top_features, top_importances))

        return results
