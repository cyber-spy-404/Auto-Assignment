"""Assignment 2 Pipeline: Decision Trees, Bagging, and Random Forest Ensembles.

Executes classification and regression modeling on Seeds and Advertising datasets.
Performs hyperparameter optimization, bias-variance analysis, out-of-bag (OOB)
evaluations, feature importances, and multi-class ROC-AUC diagnostics.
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
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, plot_tree
from sklearn.ensemble import BaggingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support, confusion_matrix,
    roc_curve, auc, mean_squared_error, r2_score, classification_report
)
from sklearn.preprocessing import label_binarize

logger = logging.getLogger("Assignment2")


class Assignment2Pipeline:
    """End-to-end execution of Assignment 2 tasks (a) through (j)."""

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

    def run_decision_tree_seeds(self, df_seeds: pd.DataFrame) -> Dict[str, Any]:
        """Evaluates Decision Tree Classifier with Gini/Entropy and Bias-Variance analysis."""
        logger.info("Executing Decision Tree Classifier on Seeds dataset...")
        results = {}

        feature_cols = [c for c in df_seeds.columns if c != "Class"]
        X = df_seeds[feature_cols].values
        y = df_seeds["Class"].values
        class_names = ["Kama", "Rosa", "Canadian"]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42, stratify=y
        )
        results["splits"] = {"n_train": len(y_train), "n_test": len(y_test)}

        # 1. Compare Criteria: Gini vs Entropy
        dt_gini = DecisionTreeClassifier(criterion="gini", max_depth=4, random_state=42)
        dt_gini.fit(X_train, y_train)
        pred_gini = dt_gini.predict(X_test)
        acc_gini = accuracy_score(y_test, pred_gini)

        dt_entropy = DecisionTreeClassifier(criterion="entropy", max_depth=4, random_state=42)
        dt_entropy.fit(X_train, y_train)
        pred_entropy = dt_entropy.predict(X_test)
        acc_entropy = accuracy_score(y_test, pred_entropy)

        results["gini_vs_entropy"] = {
            "gini_accuracy": acc_gini,
            "entropy_accuracy": acc_entropy,
        }

        # 2. Bias-Variance & Overfitting Analysis (Depths 1 to 10)
        train_accs = []
        test_accs = []
        cv_means = []
        depths = list(range(1, 11))
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

        for d in depths:
            clf = DecisionTreeClassifier(max_depth=d, random_state=42)
            clf.fit(X_train, y_train)
            train_accs.append(accuracy_score(y_train, clf.predict(X_train)))
            test_accs.append(accuracy_score(y_test, clf.predict(X_test)))
            cv_scores = cross_val_score(clf, X, y, cv=skf, scoring="accuracy")
            cv_means.append(cv_scores.mean())

        results["depth_tuning"] = {
            "depths": depths,
            "train_accs": train_accs,
            "test_accs": test_accs,
            "cv_means": cv_means,
            "optimal_depth": depths[int(np.argmax(cv_means))],
        }

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot(depths, train_accs, "o-", color="#EF4444", label="Train Accuracy (Underfitting vs Overfitting)", linewidth=2)
        ax.plot(depths, test_accs, "s-", color="#0D6EFD", label="Holdout Test Accuracy", linewidth=2)
        ax.plot(depths, cv_means, "^--", color="#0F766E", label="5-Fold Cross-Validation Mean", linewidth=2)
        opt_d = results["depth_tuning"]["optimal_depth"]
        ax.axvline(opt_d, color="#F59E0B", linestyle=":", linewidth=2, label=f"Optimal Depth ({opt_d})")
        ax.set_title("Decision Tree Complexity Curve (Bias-Variance Tradeoff)", fontweight="bold", color="#1B365D", pad=12)
        ax.set_xlabel("Tree Max Depth", fontweight="bold")
        ax.set_ylabel("Accuracy Score", fontweight="bold")
        ax.set_xticks(depths)
        ax.set_ylim(0.70, 1.02)
        ax.legend(loc="lower right", frameon=True)
        bv_path = os.path.join(self.fig_dir, "assign2_tree_bias_variance.png")
        fig.savefig(bv_path, dpi=300)
        plt.close(fig)
        results["fig_bias_variance"] = bv_path

        # 3. Decision Tree Architecture Plot
        opt_tree = DecisionTreeClassifier(max_depth=3, random_state=42)
        opt_tree.fit(X_train, y_train)
        fig, ax = plt.subplots(figsize=(14, 8))
        plot_tree(opt_tree, feature_names=feature_cols, class_names=class_names,
                  filled=True, rounded=True, precision=2, ax=ax, fontsize=10)
        ax.set_title("Pruned Decision Tree Topology (Depth = 3)", fontweight="bold", color="#1B365D", pad=12)
        tree_path = os.path.join(self.fig_dir, "assign2_tree_topology.png")
        fig.savefig(tree_path, dpi=300)
        plt.close(fig)
        results["fig_tree_topology"] = tree_path

        return results

    def run_decision_tree_regressor(self, df_adv: pd.DataFrame) -> Dict[str, Any]:
        """Trains Decision Tree Regressor on Advertising dataset to predict Sales."""
        logger.info("Executing Decision Tree Regressor on Advertising dataset...")
        results = {}
        X = df_adv[["TV", "Radio", "Newspaper"]].values
        y = df_adv["Sales"].values

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)

        reg = DecisionTreeRegressor(max_depth=4, random_state=42)
        reg.fit(X_train, y_train)
        pred = reg.predict(X_test)

        r2 = r2_score(y_test, pred)
        mse = mean_squared_error(y_test, pred)
        rmse = np.sqrt(mse)

        results["r2"] = r2
        results["mse"] = mse
        results["rmse"] = rmse
        return results

    def run_bagging_and_random_forest(self, df_seeds: pd.DataFrame) -> Dict[str, Any]:
        """Trains and contrasts Bagging and Random Forest Ensembles with OOB and ROC analysis."""
        logger.info("Executing Bagging & Random Forest Ensembles...")
        results = {}

        feature_cols = [c for c in df_seeds.columns if c != "Class"]
        X = df_seeds[feature_cols].values
        y = df_seeds["Class"].values
        class_names = ["Kama", "Rosa", "Canadian"]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42, stratify=y
        )

        # 1. Single Decision Tree Baseline
        dt = DecisionTreeClassifier(max_depth=4, random_state=42)
        dt.fit(X_train, y_train)
        pred_dt = dt.predict(X_test)
        acc_dt = accuracy_score(y_test, pred_dt)

        # 2. Bagging Classifier with version-safe parameter introspection
        bag_param = "estimator" if "estimator" in inspect.signature(BaggingClassifier.__init__).parameters else "base_estimator"
        bag_kwargs = {
            bag_param: DecisionTreeClassifier(max_depth=4, random_state=42),
            "n_estimators": 50,
            "oob_score": True,
            "random_state": 42,
        }
        bag = BaggingClassifier(**bag_kwargs)
        bag.fit(X_train, y_train)
        pred_bag = bag.predict(X_test)
        acc_bag = accuracy_score(y_test, pred_bag)
        oob_bag = bag.oob_score_

        # 3. Random Forest Classifier
        rf = RandomForestClassifier(n_estimators=100, max_depth=5, oob_score=True, random_state=42)
        rf.fit(X_train, y_train)
        pred_rf = rf.predict(X_test)
        acc_rf = accuracy_score(y_test, pred_rf)
        oob_rf = rf.oob_score_

        p_rf, r_rf, f1_rf, _ = precision_recall_fscore_support(y_test, pred_rf, average="weighted")
        results["models_comparison"] = {
            "decision_tree": {"accuracy": acc_dt, "oob_score": None},
            "bagging": {"accuracy": acc_bag, "oob_score": oob_bag},
            "random_forest": {
                "accuracy": acc_rf,
                "precision": p_rf,
                "recall": r_rf,
                "f1": f1_rf,
                "oob_score": oob_rf,
            },
        }

        # 4. Confusion Matrix Comparison (3-panel)
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
        models_preds = [
            ("Single Decision Tree", pred_dt, axes[0]),
            ("Bagging Classifier (50 Trees)", pred_bag, axes[1]),
            ("Random Forest (100 Trees)", pred_rf, axes[2]),
        ]
        for title, preds, ax in models_preds:
            cm = confusion_matrix(y_test, preds)
            sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
                        xticklabels=class_names, yticklabels=class_names, linewidths=1)
            ax.set_title(title, fontweight="bold", color="#1B365D")
            ax.set_xlabel("Predicted Variety")
            ax.set_ylabel("True Variety")

        plt.suptitle("Ensemble Confusion Matrix Diagnostics (Wheat Seeds)", fontsize=14, fontweight="bold", y=1.03)
        cm_path = os.path.join(self.fig_dir, "assign2_confusion_matrices.png")
        fig.savefig(cm_path, dpi=300)
        plt.close(fig)
        results["fig_confusion"] = cm_path

        # 5. Feature Importances: Random Forest vs Single Tree
        rf_importances = rf.feature_importances_
        dt_importances = dt.feature_importances_
        results["feature_importances"] = dict(zip(feature_cols, rf_importances))

        fig, ax = plt.subplots(figsize=(9, 5))
        y_indices = np.arange(len(feature_cols))
        bar_width = 0.38
        ax.barh(y_indices - bar_width / 2, dt_importances, height=bar_width, label="Decision Tree (MDI)", color="#93C5FD")
        ax.barh(y_indices + bar_width / 2, rf_importances, height=bar_width, label="Random Forest (100 Trees)", color="#1B365D")
        ax.set_yticks(y_indices)
        ax.set_yticklabels(feature_cols)
        ax.invert_yaxis()
        ax.set_xlabel("Mean Decrease in Impurity (Gini Importance)", fontweight="bold")
        ax.set_title("Feature Importance Hierarchy across Seeds Morphology", fontweight="bold", color="#1B365D", pad=12)
        ax.legend(loc="lower right")
        fi_path = os.path.join(self.fig_dir, "assign2_feature_importances.png")
        fig.savefig(fi_path, dpi=300)
        plt.close(fig)
        results["fig_features"] = fi_path

        # 6. Multi-class ROC-AUC Curve (One-vs-Rest)
        y_test_bin = label_binarize(y_test, classes=[1, 2, 3])
        y_score_rf = rf.predict_proba(X_test)
        fig, ax = plt.subplots(figsize=(8, 6))
        colors = ["#0D6EFD", "#0F766E", "#8B5CF6"]
        auc_scores = {}
        for i, (name, color) in enumerate(zip(class_names, colors)):
            fpr, tpr, _ = roc_curve(y_test_bin[:, i], y_score_rf[:, i])
            roc_auc = auc(fpr, tpr)
            auc_scores[name] = roc_auc
            ax.plot(fpr, tpr, color=color, linewidth=2, label=f"ROC: {name} (AUC = {roc_auc:.3f})")

        ax.plot([0, 1], [0, 1], "k--", linewidth=1.5, label="Random Baseline")
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel("False Positive Rate", fontweight="bold")
        ax.set_ylabel("True Positive Rate", fontweight="bold")
        ax.set_title("Random Forest Multi-Class One-vs-Rest ROC Curves", fontweight="bold", color="#1B365D", pad=12)
        ax.legend(loc="lower right")
        roc_path = os.path.join(self.fig_dir, "assign2_roc_curves.png")
        fig.savefig(roc_path, dpi=300)
        plt.close(fig)
        results["fig_roc"] = roc_path
        results["auc_scores"] = auc_scores

        return results

    def execute(self, df_seeds: pd.DataFrame, df_adv: pd.DataFrame) -> Dict[str, Any]:
        """Runs all Assignment 2 analyses and returns consolidated outputs."""
        dt_res = self.run_decision_tree_seeds(df_seeds)
        reg_res = self.run_decision_tree_regressor(df_adv)
        ens_res = self.run_bagging_and_random_forest(df_seeds)
        return {"decision_tree": dt_res, "regressor": reg_res, "ensembles": ens_res}
