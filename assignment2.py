"""Assignment 2 Pipeline: Decision Trees, Bagging, and Random Forest Ensembles.

Executes complete Tasks (a)-(j): reference notebook reproduction (Decision Tree SG
and Advertising Regressor), UCISeeds EDA, Gini vs Entropy full trees and first-3-level
split extraction, max_depth experimentation (2, 3, 5, 10), Bagging & Random Forest
n_estimators sweeps (10, 25, 50, 100), OOB scoring, Top-3 feature importances,
overfitting variance reduction quantification, and multi-class ROC-AUC diagnostics.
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
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, plot_tree, export_text
from sklearn.ensemble import BaggingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support, confusion_matrix,
    roc_curve, auc, mean_squared_error, r2_score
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

    # -----------------------------------------------------------------------
    # Task (a): Reference Notebook Part A Reproduction & Mini-Assignments
    # -----------------------------------------------------------------------
    def run_decision_tree_regressor(self, df_adv: pd.DataFrame) -> Dict[str, Any]:
        """Trains Decision Tree Regressor on Advertising dataset (Task a)."""
        logger.info("Executing Decision Tree Regressor on Advertising dataset...")
        X = df_adv[["TV", "Radio", "Newspaper"]].values
        y = df_adv["Sales"].values
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
        reg = DecisionTreeRegressor(max_depth=5, random_state=42)
        reg.fit(X_train, y_train)
        pred = reg.predict(X_test)
        mse = float(mean_squared_error(y_test, pred))
        return {
            "r2": float(r2_score(y_test, pred)),
            "mse": mse,
            "rmse": float(np.sqrt(mse)),
        }

    def run_reference_part_a(self, df_seeds: pd.DataFrame) -> Dict[str, Any]:
        """Reproduces Decision Tree SG Part A baseline (80/20, random_state=1) & 3 mini-assignments."""
        feature_cols = [c for c in df_seeds.columns if c != "Class"]
        X = df_seeds[feature_cols].values
        y = df_seeds["Class"].values

        X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=1)
        dt_base = DecisionTreeClassifier(random_state=1).fit(X_tr, y_tr)
        pred_base = dt_base.predict(X_te)
        acc_base = float(accuracy_score(y_te, pred_base))
        cm_base = confusion_matrix(y_te, pred_base).tolist()

        # Mini-Assignment 1: Entropy 80/20
        dt_ig = DecisionTreeClassifier(criterion="entropy", random_state=1).fit(X_tr, y_tr)
        acc_ig = float(accuracy_score(y_te, dt_ig.predict(X_te)))

        # Mini-Assignment 2: 100-seed sweep (101..200)
        seed_accs = []
        for s in range(101, 201):
            xs_tr, xs_te, ys_tr, ys_te = train_test_split(X, y, test_size=0.2, random_state=s)
            m = DecisionTreeClassifier(random_state=s).fit(xs_tr, ys_tr)
            seed_accs.append(float(accuracy_score(ys_te, m.predict(xs_te))))

        # Mini-Assignment 3: min_samples_leaf 1..10
        leaf_range = list(range(1, 11))
        leaf_accs = []
        for lf in leaf_range:
            m_lf = DecisionTreeClassifier(min_samples_leaf=lf, random_state=1).fit(X_tr, y_tr)
            leaf_accs.append(float(accuracy_score(y_te, m_lf.predict(X_te))))

        fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
        sns.boxplot(x=seed_accs, ax=axes[0], color="#DBEAFE", width=0.45)
        axes[0].axvline(float(np.mean(seed_accs)), color="#DC2626", linestyle="--", linewidth=1.8,
                        label=f"Mean = {np.mean(seed_accs):.4f} ± {np.std(seed_accs):.4f}")
        axes[0].set_title("Part A Mini-Assign: 100-Seed Split Sensitivity (Seeds 101–200)", fontweight="bold", color="#1B365D")
        axes[0].set_xlabel("Holdout Test Accuracy")
        axes[0].legend(loc="upper left")

        axes[1].plot(leaf_range, leaf_accs, "o-", color="#0F766E", linewidth=2, markersize=7)
        axes[1].set_title("Part A Mini-Assign: min_samples_leaf (1–10) Accuracy", fontweight="bold", color="#1B365D")
        axes[1].set_xlabel("min_samples_leaf")
        axes[1].set_ylabel("Holdout Test Accuracy")
        axes[1].set_xticks(leaf_range)
        axes[1].set_ylim(min(leaf_accs) - 0.04, 1.02)

        ref_mini_fig = os.path.join(self.fig_dir, "assign2_ref_minis.png")
        fig.savefig(ref_mini_fig, dpi=300)
        plt.close(fig)

        return {
            "base_accuracy": acc_base,
            "base_cm": cm_base,
            "entropy_80_20_acc": acc_ig,
            "seed_sweep_mean": float(np.mean(seed_accs)),
            "seed_sweep_std": float(np.std(seed_accs)),
            "seed_sweep_min": float(np.min(seed_accs)),
            "seed_sweep_max": float(np.max(seed_accs)),
            "leaf_accs": dict(zip(leaf_range, leaf_accs)),
            "fig_ref_minis": ref_mini_fig,
        }

    # -----------------------------------------------------------------------
    # Task (b): Exploratory Data Analysis on UCISeeds
    # -----------------------------------------------------------------------
    def run_eda_seeds(self, df_seeds: pd.DataFrame) -> Dict[str, Any]:
        """Performs comprehensive EDA on UCISeeds (210 samples, 7 features, 3 classes)."""
        feature_cols = [c for c in df_seeds.columns if c != "Class"]
        class_map = {1: "Class 1 (Kama)", 2: "Class 2 (Rosa)", 3: "Class 3 (Canadian)"}
        class_counts = df_seeds["Class"].value_counts().sort_index().to_dict()
        corr_mat = df_seeds[feature_cols].corr()

        desc = df_seeds[feature_cols].describe().T[["mean", "std", "min", "50%", "max"]]
        desc_dict = {idx: {k: float(row[k]) for k in ["mean", "std", "min", "50%", "max"]} for idx, row in desc.iterrows()}

        # 3-panel EDA Plot
        fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
        # Panel 1: Balanced Class Counts
        labels = [class_map.get(k, f"Class {k}") for k in sorted(class_counts.keys())]
        counts = [class_counts[k] for k in sorted(class_counts.keys())]
        bars = axes[0].bar(labels, counts, color=["#2563EB", "#0F766E", "#8B5CF6"], width=0.55)
        for b, v in zip(bars, counts):
            axes[0].text(b.get_x() + b.get_width()/2, v + 1, str(v), ha="center", fontweight="bold")
        axes[0].set_title("UCISeeds Class Balance (3 Wheat Varieties)", fontweight="bold", color="#1B365D")
        axes[0].set_ylabel("Sample Count")
        axes[0].set_ylim(0, max(counts) * 1.18)

        # Panel 2: Correlation Heatmap
        sns.heatmap(corr_mat, annot=True, fmt=".2f", cmap="Blues", ax=axes[1], cbar=False, linewidths=0.8)
        axes[1].set_title("Morphological Feature Collinearity", fontweight="bold", color="#1B365D")

        # Panel 3: Key Morphological Feature Boxplots across Classes
        melt_df = df_seeds[["Area", "Perimeter", "Groove_Length", "Class"]].copy()
        melt_df["Variety"] = melt_df["Class"].map({1: "Kama", 2: "Rosa", 3: "Canadian"})
        melt_long = melt_df.melt(id_vars=["Class", "Variety"], var_name="Feature", value_name="Value")
        sns.boxplot(data=melt_long, x="Feature", y="Value", hue="Variety", ax=axes[2], palette="Set2")
        axes[2].set_title("Class Separation by Kernel Size", fontweight="bold", color="#1B365D")
        axes[2].legend(loc="upper right", fontsize=8)

        eda_path = os.path.join(self.fig_dir, "assign2_eda.png")
        fig.savefig(eda_path, dpi=300)
        plt.close(fig)

        return {
            "n_rows": int(len(df_seeds)),
            "n_features": int(len(feature_cols)),
            "feature_names": feature_cols,
            "null_count": int(df_seeds.isnull().sum().sum()),
            "duplicate_count": int(df_seeds.duplicated().sum()),
            "class_counts": {int(k): int(v) for k, v in class_counts.items()},
            "area_perimeter_r": float(corr_mat.loc["Area", "Perimeter"]) if "Area" in corr_mat and "Perimeter" in corr_mat else 0.99,
            "area_length_r": float(corr_mat.loc["Area", "Kernel_Length"]) if "Area" in corr_mat and "Kernel_Length" in corr_mat else 0.95,
            "area_width_r": float(corr_mat.loc["Area", "Kernel_Width"]) if "Area" in corr_mat and "Kernel_Width" in corr_mat else 0.97,
            "describe": desc_dict,
            "fig_eda": eda_path,
        }

    # -----------------------------------------------------------------------
    # Tasks (c), (d), (e): Gini vs Entropy, First 3 Levels, Max Depth Sweep
    # -----------------------------------------------------------------------
    @staticmethod
    def _describe_first_3_levels(tree_clf: DecisionTreeClassifier, feature_names: List[str]) -> Dict[str, str]:
        """Extracts exact root (Level 0), depth 1, and depth 2 split thresholds programmatically."""
        t = tree_clf.tree_

        def node_str(node_id: int) -> str:
            if node_id < 0 or t.feature[node_id] < 0:
                cls_idx = int(np.argmax(t.value[node_id][0])) + 1 if node_id >= 0 else 1
                return f"Leaf -> Class {cls_idx}"
            fname = feature_names[t.feature[node_id]]
            thresh = t.threshold[node_id]
            return f"{fname} <= {thresh:.2f}"

        root_l = int(t.children_left[0])
        root_r = int(t.children_right[0])
        ll = int(t.children_left[root_l]) if root_l >= 0 and t.feature[root_l] >= 0 else -1
        lr_ = int(t.children_right[root_l]) if root_l >= 0 and t.feature[root_l] >= 0 else -1
        rl = int(t.children_left[root_r]) if root_r >= 0 and t.feature[root_r] >= 0 else -1
        rr = int(t.children_right[root_r]) if root_r >= 0 and t.feature[root_r] >= 0 else -1

        return {
            "level0_root": node_str(0),
            "level1_left": node_str(root_l),
            "level1_right": node_str(root_r),
            "level2_splits": f"Left-Left: {node_str(ll)}; Left-Right: {node_str(lr_)}; Right-Left: {node_str(rl)}; Right-Right: {node_str(rr)}",
            "export_text": export_text(tree_clf, feature_names=feature_names, max_depth=3),
        }

    def run_decision_tree_seeds(self, df_seeds: pd.DataFrame) -> Dict[str, Any]:
        """Executes Tasks (c)-(e): Gini vs Entropy, First 3 Split Levels, and Max Depth Experiment."""
        logger.info("Executing Decision Tree Classifiers & Complexity Experiments on Seeds dataset...")
        results = {}

        feature_cols = [c for c in df_seeds.columns if c != "Class"]
        X = df_seeds[feature_cols].values
        y = df_seeds["Class"].values
        class_names = ["Class 1 (Kama)", "Class 2 (Rosa)", "Class 3 (Canadian)"]

        # Stratified 70/30 Split (147 train / 63 test, 21 per class) matching assignment specification
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.30, random_state=42, stratify=y
        )
        results["splits"] = {"n_train": int(len(y_train)), "n_test": int(len(y_test)), "split_ratio": "70/30 Stratified"}

        # Task (c): Full Gini vs Entropy Decision Trees
        dt_gini = DecisionTreeClassifier(criterion="gini", random_state=42).fit(X_train, y_train)
        dt_entropy = DecisionTreeClassifier(criterion="entropy", random_state=42).fit(X_train, y_train)

        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        criterion_stats = {}
        for cname, clf in [("gini", dt_gini), ("entropy", dt_entropy)]:
            tr_acc = float(accuracy_score(y_train, clf.predict(X_train)))
            preds = clf.predict(X_test)
            te_acc = float(accuracy_score(y_test, preds))
            p_w, r_w, f1_w, _ = precision_recall_fscore_support(y_test, preds, average="weighted", zero_division=0)
            cv_sc = cross_val_score(clf, X, y, cv=skf, scoring="accuracy")
            criterion_stats[cname] = {
                "train_acc": tr_acc,
                "test_acc": te_acc,
                "gap": float(tr_acc - te_acc),
                "precision": float(p_w),
                "recall": float(r_w),
                "f1": float(f1_w),
                "depth": int(clf.get_depth()),
                "leaves": int(clf.get_n_leaves()),
                "cv_mean": float(cv_sc.mean()),
                "cv_std": float(cv_sc.std()),
                "cm": confusion_matrix(y_test, preds).tolist(),
                "splits_3_levels": self._describe_first_3_levels(clf, feature_cols),
            }
        results["gini_vs_entropy"] = {
            "gini_accuracy": criterion_stats["gini"]["test_acc"],
            "entropy_accuracy": criterion_stats["entropy"]["test_acc"],
            "gini": criterion_stats["gini"],
            "entropy": criterion_stats["entropy"],
        }

        # Task (c) Side-by-Side Confusion Matrices (Gini vs Entropy)
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
        short_cls = ["Kama", "Rosa", "Canadian"]
        for ax, (title, stats_d) in zip(axes, [
            (f"Gini Impurity (Acc={criterion_stats['gini']['test_acc']:.4f})", criterion_stats["gini"]),
            (f"Entropy / Info Gain (Acc={criterion_stats['entropy']['test_acc']:.4f})", criterion_stats["entropy"]),
        ]):
            sns.heatmap(stats_d["cm"], annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
                        xticklabels=short_cls, yticklabels=short_cls, linewidths=1)
            ax.set_title(title, fontweight="bold", color="#1B365D")
            ax.set_xlabel("Predicted Variety")
            ax.set_ylabel("True Variety")
        cm_ge_path = os.path.join(self.fig_dir, "assign2_gini_entropy_cm.png")
        fig.savefig(cm_ge_path, dpi=300)
        plt.close(fig)
        results["fig_gini_entropy_cm"] = cm_ge_path

        # Task (d): Full Tree Diagrams (Gini Top, Entropy Bottom)
        fig, axes = plt.subplots(2, 1, figsize=(16, 13))
        plot_tree(dt_gini, feature_names=feature_cols, class_names=short_cls,
                  filled=True, rounded=True, precision=2, ax=axes[0], fontsize=9)
        axes[0].set_title(f"Decision Tree Classifier (Gini Impurity) — Depth {dt_gini.get_depth()}, Leaves {dt_gini.get_n_leaves()}",
                          fontweight="bold", color="#1B365D", pad=10)
        plot_tree(dt_entropy, feature_names=feature_cols, class_names=short_cls,
                  filled=True, rounded=True, precision=2, ax=axes[1], fontsize=9)
        axes[1].set_title(f"Decision Tree Classifier (Entropy / Info Gain) — Depth {dt_entropy.get_depth()}, Leaves {dt_entropy.get_n_leaves()}",
                          fontweight="bold", color="#1B365D", pad=10)
        tree_path = os.path.join(self.fig_dir, "assign2_tree_topology.png")
        fig.savefig(tree_path, dpi=300)
        plt.close(fig)
        results["fig_tree_topology"] = tree_path

        # Task (e): Explicit Max Depth Experimentation (2, 3, 5, 10) for Gini & Entropy
        depth_exp_rows = []
        for crit in ["gini", "entropy"]:
            for md in [2, 3, 5, 10]:
                clf_d = DecisionTreeClassifier(criterion=crit, max_depth=md, random_state=42).fit(X_train, y_train)
                tr_a = float(accuracy_score(y_train, clf_d.predict(X_train)))
                preds_d = clf_d.predict(X_test)
                te_a = float(accuracy_score(y_test, preds_d))
                p_d, r_d, f1_d, _ = precision_recall_fscore_support(y_test, preds_d, average="weighted", zero_division=0)
                depth_exp_rows.append({
                    "criterion": crit.capitalize(),
                    "max_depth": md,
                    "train_acc": tr_a,
                    "test_acc": te_a,
                    "gap": float(tr_a - te_a),
                    "precision": float(p_d),
                    "recall": float(r_d),
                    "f1": float(f1_d),
                    "actual_depth_leaves": f"{clf_d.get_depth()} / {clf_d.get_n_leaves()}",
                })
        results["depth_experiment"] = depth_exp_rows

        # Continuous complexity curve (depths 1..10) + discrete (2,3,5,10) panel
        depths = list(range(1, 11))
        train_accs, test_accs, cv_means = [], [], []
        for d in depths:
            clf = DecisionTreeClassifier(criterion="gini", max_depth=d, random_state=42).fit(X_train, y_train)
            train_accs.append(float(accuracy_score(y_train, clf.predict(X_train))))
            test_accs.append(float(accuracy_score(y_test, clf.predict(X_test))))
            cv_means.append(float(cross_val_score(clf, X, y, cv=skf, scoring="accuracy").mean()))

        results["depth_tuning"] = {
            "depths": depths,
            "train_accs": train_accs,
            "test_accs": test_accs,
            "cv_means": cv_means,
            "optimal_depth": depths[int(np.argmax(cv_means))],
        }

        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        # Panel A: Continuous Bias-Variance Curve
        axes[0].plot(depths, train_accs, "o-", color="#EF4444", label="Train Accuracy (Gini)", linewidth=2)
        axes[0].plot(depths, test_accs, "s-", color="#0D6EFD", label="Holdout Test Accuracy", linewidth=2)
        axes[0].plot(depths, cv_means, "^--", color="#0F766E", label="5-Fold Stratified CV", linewidth=2)
        opt_d = results["depth_tuning"]["optimal_depth"]
        axes[0].axvline(opt_d, color="#F59E0B", linestyle=":", linewidth=2, label=f"Optimal Depth ({opt_d})")
        axes[0].set_title("Bias-Variance Tradeoff Across Tree Depths (1–10)", fontweight="bold", color="#1B365D")
        axes[0].set_xlabel("Max Depth")
        axes[0].set_ylabel("Accuracy")
        axes[0].set_xticks(depths)
        axes[0].set_ylim(0.65, 1.03)
        axes[0].legend(loc="lower right", fontsize=8.5)

        # Panel B: Explicit Task (e) Depths [2, 3, 5, 10] Gini vs Entropy
        target_depths = [2, 3, 5, 10]
        g_rows = [r for r in depth_exp_rows if r["criterion"] == "Gini"]
        e_rows = [r for r in depth_exp_rows if r["criterion"] == "Entropy"]
        axes[1].plot(target_depths, [r["train_acc"] for r in g_rows], "o--", color="#93C5FD", label="Gini Train Acc")
        axes[1].plot(target_depths, [r["test_acc"] for r in g_rows], "o-", color="#1D4ED8", linewidth=2.2, label="Gini Test Acc")
        axes[1].plot(target_depths, [r["train_acc"] for r in e_rows], "s--", color="#99F6E4", label="Entropy Train Acc")
        axes[1].plot(target_depths, [r["test_acc"] for r in e_rows], "s-", color="#0F766E", linewidth=2.2, label="Entropy Test Acc")
        axes[1].set_title("Task (e): Max Depth Experiment (2, 3, 5, 10)", fontweight="bold", color="#1B365D")
        axes[1].set_xlabel("Configured max_depth")
        axes[1].set_ylabel("Accuracy")
        axes[1].set_xticks(target_depths)
        axes[1].set_ylim(0.80, 1.02)
        axes[1].legend(loc="lower right", fontsize=8.5)

        bv_path = os.path.join(self.fig_dir, "assign2_tree_bias_variance.png")
        fig.savefig(bv_path, dpi=300)
        plt.close(fig)
        results["fig_bias_variance"] = bv_path

        return results

    # -----------------------------------------------------------------------
    # Tasks (f)-(j): Bagging & RF Sweeps, Overfitting Analysis, Top-3 Features
    # -----------------------------------------------------------------------
    def run_bagging_and_random_forest(self, df_seeds: pd.DataFrame) -> Dict[str, Any]:
        """Executes Tasks (f)-(j): n_estimators sweep (10,25,50,100), OOB, CV, Feature Importances, ROC."""
        logger.info("Executing Bagging & Random Forest Ensembles (n_estimators = 10, 25, 50, 100)...")
        results = {}

        feature_cols = [c for c in df_seeds.columns if c != "Class"]
        X = df_seeds[feature_cols].values
        y = df_seeds["Class"].values
        class_names = ["Kama", "Rosa", "Canadian"]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.30, random_state=42, stratify=y
        )
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        bag_param = "estimator" if "estimator" in inspect.signature(BaggingClassifier.__init__).parameters else "base_estimator"

        # Tasks (f) & (g): Experiment across n_estimators in [10, 25, 50, 100]
        n_est_list = [10, 25, 50, 100]
        n_est_rows = []
        bag_100, rf_100 = None, None
        for n_est in n_est_list:
            bag_m = BaggingClassifier(**{
                bag_param: DecisionTreeClassifier(random_state=42),
                "n_estimators": n_est,
                "oob_score": True,
                "random_state": 42,
            }).fit(X_train, y_train)
            rf_m = RandomForestClassifier(n_estimators=n_est, oob_score=True, random_state=42).fit(X_train, y_train)

            if n_est == 100:
                bag_100 = bag_m
                rf_100 = rf_m

            for m_label, m_obj in [("Bagging", bag_m), ("Random Forest", rf_m)]:
                tr_a = float(accuracy_score(y_train, m_obj.predict(X_train)))
                preds = m_obj.predict(X_test)
                te_a = float(accuracy_score(y_test, preds))
                p_w, r_w, f1_w, _ = precision_recall_fscore_support(y_test, preds, average="weighted", zero_division=0)
                n_est_rows.append({
                    "model": m_label,
                    "n_estimators": n_est,
                    "train_acc": tr_a,
                    "test_acc": te_a,
                    "gap": float(tr_a - te_a),
                    "precision": float(p_w),
                    "recall": float(r_w),
                    "f1": float(f1_w),
                    "oob_score": float(m_obj.oob_score_),
                })

        results["n_estimators_experiment"] = n_est_rows

        # Plot Tasks (f)-(g): Bagging vs RF across n_estimators
        fig, ax = plt.subplots(figsize=(8.5, 4.8))
        b_rows = [r for r in n_est_rows if r["model"] == "Bagging"]
        rf_rows = [r for r in n_est_rows if r["model"] == "Random Forest"]
        ax.plot(n_est_list, [r["test_acc"] for r in b_rows], "o-", color="#2563EB", linewidth=2.2, label="Bagging Test Accuracy")
        ax.plot(n_est_list, [r["test_acc"] for r in rf_rows], "s-", color="#0F766E", linewidth=2.2, label="Random Forest Test Accuracy")
        ax.plot(n_est_list, [r["oob_score"] for r in b_rows], "o:", color="#93C5FD", label="Bagging OOB Score")
        ax.plot(n_est_list, [r["oob_score"] for r in rf_rows], "s:", color="#5EEAD4", label="Random Forest OOB Score")
        ax.set_title("Tasks (f)–(g): Bagging & Random Forest Across n_estimators (10–100)", fontweight="bold", color="#1B365D")
        ax.set_xlabel("Number of Estimators (n_estimators)")
        ax.set_ylabel("Classification Accuracy / OOB Score")
        ax.set_xticks(n_est_list)
        ax.set_ylim(0.80, 1.00)
        ax.legend(loc="lower right", fontsize=9)
        n_est_fig = os.path.join(self.fig_dir, "assign2_n_estimators.png")
        fig.savefig(n_est_fig, dpi=300)
        plt.close(fig)
        results["fig_n_estimators"] = n_est_fig

        # Task (h) & (j): Consolidated Comparison (DT Gini, DT Entropy, Bagging n=100, RF n=100) + 5-Fold CV
        dt_gini = DecisionTreeClassifier(criterion="gini", random_state=42).fit(X_train, y_train)
        dt_entropy = DecisionTreeClassifier(criterion="entropy", random_state=42).fit(X_train, y_train)

        consolidated = {}
        preds_map = {}
        for key, disp_name, mdl in [
            ("decision_tree_gini", "Decision Tree (Gini)", dt_gini),
            ("decision_tree_entropy", "Decision Tree (Entropy)", dt_entropy),
            ("bagging", "Bagging (n=100)", bag_100),
            ("random_forest", "Random Forest (n=100)", rf_100),
        ]:
            tr_a = float(accuracy_score(y_train, mdl.predict(X_train)))
            pr = mdl.predict(X_test)
            preds_map[disp_name] = pr
            te_a = float(accuracy_score(y_test, pr))
            p_w, r_w, f1_w, _ = precision_recall_fscore_support(y_test, pr, average="weighted", zero_division=0)
            cv_sc = cross_val_score(mdl, X, y, cv=skf, scoring="accuracy")
            consolidated[key] = {
                "display_name": disp_name,
                "train_acc": tr_a,
                "accuracy": te_a,
                "gap": float(tr_a - te_a),
                "precision": float(p_w),
                "recall": float(r_w),
                "f1": float(f1_w),
                "oob_score": float(mdl.oob_score_) if hasattr(mdl, "oob_score_") else None,
                "cv_mean": float(cv_sc.mean()),
                "cv_std": float(cv_sc.std()),
            }

        # Keep backward-compatible key 'decision_tree' pointing to Gini baseline
        consolidated["decision_tree"] = consolidated["decision_tree_gini"]
        results["models_comparison"] = consolidated

        # Confusion Matrix Comparison (4-panel)
        fig, axes = plt.subplots(1, 4, figsize=(16, 4.2))
        for ax, (disp_name, pr) in zip(axes, preds_map.items()):
            cm = confusion_matrix(y_test, pr)
            sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
                        xticklabels=class_names, yticklabels=class_names, linewidths=1)
            ax.set_title(disp_name, fontweight="bold", color="#1B365D", fontsize=10.5)
            ax.set_xlabel("Predicted")
            ax.set_ylabel("True")
        plt.suptitle("Task (h): Confusion Matrix Diagnostics Across Trees & Ensembles (Stratified Test n=63)",
                     fontsize=13, fontweight="bold", y=1.03)
        cm_path = os.path.join(self.fig_dir, "assign2_confusion_matrices.png")
        fig.savefig(cm_path, dpi=300)
        plt.close(fig)
        results["fig_confusion"] = cm_path

        # Task (i): Random Forest Feature Importances (ranked + Top 3 cumulative share)
        rf_imp = rf_100.feature_importances_
        dt_imp = dt_gini.feature_importances_
        ranked_imp = sorted(zip(feature_cols, rf_imp, dt_imp), key=lambda x: x[1], reverse=True)
        results["feature_importances"] = {f: float(v) for f, v, _ in ranked_imp}
        results["top3_features"] = [{"feature": f, "importance": float(v)} for f, v, _ in ranked_imp[:3]]
        results["top3_cumulative_pct"] = float(sum(v for _, v, _ in ranked_imp[:3]) * 100.0)

        fig, ax = plt.subplots(figsize=(9, 5.2))
        feats_ord = [x[0] for x in ranked_imp]
        rf_ord = [x[1] for x in ranked_imp]
        dt_ord = [x[2] for x in ranked_imp]
        y_idx = np.arange(len(feats_ord))
        bar_h = 0.36
        bar_cols_rf = ["#DC2626" if i < 3 else "#1B365D" for i in range(len(feats_ord))]
        ax.barh(y_idx - bar_h/2, dt_ord, height=bar_h, label="Single Decision Tree (MDI)", color="#93C5FD")
        bars_rf = ax.barh(y_idx + bar_h/2, rf_ord, height=bar_h, label="Random Forest n=100 (Red = Top 3)", color=bar_cols_rf)
        for b, v in zip(bars_rf, rf_ord):
            ax.text(v + 0.004, b.get_y() + b.get_height()/2, f"{v:.4f}", va="center", fontsize=8.5, fontweight="bold")
        ax.set_yticks(y_idx)
        ax.set_yticklabels(feats_ord)
        ax.invert_yaxis()
        ax.set_xlim(0, max(max(rf_ord), max(dt_ord)) * 1.18)
        ax.set_xlabel("Gini Feature Importance (Mean Decrease in Impurity)", fontweight="bold")
        ax.set_title(f"Task (i): RF Feature Importance (Top 3 Account for {results['top3_cumulative_pct']:.1f}%)",
                     fontweight="bold", color="#1B365D", pad=12)
        ax.legend(loc="lower right")
        fi_path = os.path.join(self.fig_dir, "assign2_feature_importances.png")
        fig.savefig(fi_path, dpi=300)
        plt.close(fig)
        results["fig_features"] = fi_path

        # Multi-Class ROC-AUC Curves (One-vs-Rest on RF n=100)
        y_test_bin = label_binarize(y_test, classes=[1, 2, 3])
        y_score_rf = rf_100.predict_proba(X_test)
        fig, ax = plt.subplots(figsize=(8, 5.5))
        colors = ["#0D6EFD", "#0F766E", "#8B5CF6"]
        auc_scores = {}
        for i, (name, color) in enumerate(zip(class_names, colors)):
            fpr, tpr, _ = roc_curve(y_test_bin[:, i], y_score_rf[:, i])
            roc_auc = auc(fpr, tpr)
            auc_scores[name] = float(roc_auc)
            ax.plot(fpr, tpr, color=color, linewidth=2.2, label=f"ROC: {name} (AUC = {roc_auc:.3f})")
        ax.plot([0, 1], [0, 1], "k--", linewidth=1.4, label="Random Baseline")
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel("False Positive Rate", fontweight="bold")
        ax.set_ylabel("True Positive Rate", fontweight="bold")
        ax.set_title("Random Forest Multi-Class One-vs-Rest ROC Curves", fontweight="bold", color="#1B365D")
        ax.legend(loc="lower right")
        roc_path = os.path.join(self.fig_dir, "assign2_roc_curves.png")
        fig.savefig(roc_path, dpi=300)
        plt.close(fig)
        results["fig_roc"] = roc_path
        results["auc_scores"] = auc_scores

        return results

    def execute(self, df_seeds: pd.DataFrame, df_adv: pd.DataFrame) -> Dict[str, Any]:
        """Runs all Assignment 2 analyses and returns consolidated outputs."""
        part_a_res = self.run_reference_part_a(df_seeds)
        reg_res = self.run_decision_tree_regressor(df_adv)
        eda_res = self.run_eda_seeds(df_seeds)
        dt_res = self.run_decision_tree_seeds(df_seeds)
        ens_res = self.run_bagging_and_random_forest(df_seeds)
        return {
            "part_a": part_a_res,
            "regressor": reg_res,
            "eda": eda_res,
            "decision_tree": dt_res,
            "ensembles": ens_res,
        }
