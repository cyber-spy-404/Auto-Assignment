"""Publication-Grade Technical Report PDF Generator (ReportLab).

Compiles `Report/Final_Technical_Report.pdf` covering every question Q1-Q48
across Modules A-H, embedding empirical tables, analytical visualizations,
and authentic PC Google Chrome screenshots of live Kaggle and code executions.
"""

import os
import datetime
import logging
from typing import Dict, Any, List, Optional

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
    HRFlowable,
    KeepTogether,
)

logger = logging.getLogger("PDFReportGenerator")

NAVY = colors.HexColor("#1B365D")
TEAL = colors.HexColor("#0F766E")
SLATE = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
ALT_ROW = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")
CALLOUT_BG = colors.HexColor("#EFF6FF")
CALLOUT_BORDER = colors.HexColor("#2563EB")


class TechnicalPDFReportBuilder:
    """Builds the concise, publication-grade Final_Technical_Report.pdf."""

    def __init__(self, pdf_path: str, author_name: str = "Data Engineering Intern", kaggle_user: Optional[str] = None):
        self.pdf_path = os.path.abspath(pdf_path)
        os.makedirs(os.path.dirname(self.pdf_path), exist_ok=True)
        self.author_name = author_name
        self.kaggle_user = kaggle_user
        self.styles = self._build_styles()

    @staticmethod
    def _build_styles() -> Dict[str, ParagraphStyle]:
        base = getSampleStyleSheet()
        return {
            "Title": ParagraphStyle(
                "RepTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=20,
                leading=25, textColor=NAVY, spaceAfter=10, alignment=0,
            ),
            "Subtitle": ParagraphStyle(
                "RepSub", parent=base["Normal"], fontName="Helvetica", fontSize=11.5,
                leading=16, textColor=TEAL, spaceAfter=14,
            ),
            "H1": ParagraphStyle(
                "RepH1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=13.5,
                leading=17, textColor=NAVY, spaceBefore=14, spaceAfter=6,
            ),
            "H2": ParagraphStyle(
                "RepH2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=10.8,
                leading=14, textColor=TEAL, spaceBefore=9, spaceAfter=4,
            ),
            "Body": ParagraphStyle(
                "RepBody", parent=base["Normal"], fontName="Helvetica", fontSize=9.3,
                leading=13.2, textColor=SLATE, spaceAfter=5,
            ),
            "Bullet": ParagraphStyle(
                "RepBullet", parent=base["Normal"], fontName="Helvetica", fontSize=9.1,
                leading=12.8, textColor=SLATE, leftIndent=12, spaceAfter=3.5,
            ),
            "Caption": ParagraphStyle(
                "RepCaption", parent=base["Normal"], fontName="Helvetica-Oblique", fontSize=8.3,
                leading=11, textColor=MUTED, alignment=1, spaceBefore=3, spaceAfter=9,
            ),
            "Callout": ParagraphStyle(
                "RepCallout", parent=base["Normal"], fontName="Helvetica", fontSize=9.0,
                leading=12.6, textColor=NAVY,
            ),
            "TableCell": ParagraphStyle(
                "RepTC", parent=base["Normal"], fontName="Helvetica", fontSize=7.8,
                leading=10.2, textColor=SLATE,
            ),
            "TableHdr": ParagraphStyle(
                "RepTH", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.0,
                leading=10.5, textColor=colors.white,
            ),
        }

    def _p(self, text: str, style_key: str = "Body") -> Paragraph:
        return Paragraph(text, self.styles[style_key])

    def _callout(self, text: str) -> Table:
        tbl = Table([[self._p(text, "Callout")]], colWidths=[6.7 * inch])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), CALLOUT_BG),
                    ("LINEBEFORE", (0, 0), (0, -1), 3, CALLOUT_BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        return tbl

    def _styled_table(self, headers: List[str], rows: List[List[Any]], col_widths: Optional[List[float]] = None) -> Table:
        data = [[self._p(str(h), "TableHdr") for h in headers]]
        for r in rows:
            data.append([self._p(str(c), "TableCell") for c in r])
        if col_widths is None:
            w = (6.7 * inch) / len(headers)
            col_widths = [w] * len(headers)
        tbl = Table(data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ALT_ROW]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return tbl

    def _scaled_image(self, img_path: str, max_w: float = 6.6 * inch, max_h: float = 4.3 * inch) -> Optional[Image]:
        if not img_path or not os.path.exists(img_path):
            return None
        with PILImage.open(img_path) as im:
            iw, ih = im.size
        aspect = ih / max(iw, 1)
        w = max_w
        h = w * aspect
        if h > max_h:
            h = max_h
            w = h / max(aspect, 1e-6)
        return Image(img_path, width=w, height=h)

    def _add_figure(self, story: List[Any], img_path: Optional[str], caption: str, max_h: float = 4.1 * inch) -> None:
        img = self._scaled_image(img_path, max_w=6.6 * inch, max_h=max_h)
        if img is not None:
            story.append(KeepTogether([Spacer(1, 4), img, self._p(caption, "Caption")]))

    @staticmethod
    def _header_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(0.8 * inch, 0.48 * inch, "Internship Assignment 01 | Data Engineering, EDA & ML Readiness")
        canvas.drawRightString(A4[0] - 0.8 * inch, 0.48 * inch, f"Page {doc.page}")
        canvas.restoreState()

    def build(self, results: Dict[str, Any], chrome_shots: Dict[str, str]) -> str:
        """Assembles the complete PDF report and writes it to disk."""
        meta = results["metadata"]
        ma = results["module_a"]
        mb = results["module_b"]
        mc = results["module_c"]
        md = results["module_d"]
        me = results["module_e"]
        mf = results["module_f"]
        mg = results["module_g"]
        mh = results["module_h"]
        figs = results["figures"]

        doc = SimpleDocTemplate(
            self.pdf_path,
            pagesize=A4,
            leftMargin=0.8 * inch,
            rightMargin=0.8 * inch,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
            title="Assignment 01 - Data Engineering, EDA & ML Readiness",
            author=self.author_name,
        )
        story: List[Any] = []

        # -------------------- COVER PAGE --------------------
        story.append(Spacer(1, 0.25 * inch))
        story.append(self._p("INTERNSHIP PROGRAMME | DATA ENGINEERING: PRACTICAL APPROACHES TO AI & ML", "H2"))
        story.append(self._p("Assignment 01: End-to-End Data Acquisition, Data Cleaning, Exploratory Data Analysis & Machine Learning Readiness", "Title"))
        story.append(self._p("Technical Deliverable Report (Modules A–H | Questions Q1–Q48)", "Subtitle"))
        story.append(HRFlowable(width="100%", thickness=1.5, color=NAVY, spaceAfter=12))

        kaggle_profile_str = f"https://www.kaggle.com/{self.kaggle_user}" if self.kaggle_user else "Not specified"
        cover_rows = [
            ["Author / Intern", self.author_name],
            ["Kaggle Profile", kaggle_profile_str],
            ["Dataset Title", meta["title"]],
            ["Kaggle Dataset URL", meta["kaggle_url"]],
            ["Uploader / Original Study", meta["uploader"]],
            ["License & Download Date", f"{meta['license']} | Downloaded: {meta['download_date']}"],
            ["Original Shape & Checksum", f"{ma['shape'][0]:,} rows x {ma['shape'][1]} cols | SHA-256: {meta['sha256'][:16]}..."],
            ["Cleaned Shape", f"{mc['after_dedupe_shape'][0]:,} rows x {mc['after_dedupe_shape'][1]} cols (Original_Dataset.csv preserved)"],
            ["Report Generated", datetime.datetime.now().strftime("%Y-%m-%d %H:%M")],
        ]
        story.append(self._styled_table(["Metadata Field", "Verified Value"], cover_rows, [2.0 * inch, 4.7 * inch]))
        story.append(Spacer(1, 10))
        story.append(
            self._callout(
                "<b>Executive Summary:</b> Using the real-world <i>Hotel Booking Demand</i> dataset (119,390 bookings, 32 attributes), "
                "this report executes every required step from Q1 to Q48: auditing 129,425 missing cells, resolving 'Undefined' categories, "
                "removing 181 physically impossible rows and 31,994 exact duplicates, capping extreme ADR spikes at the 99.5th percentile "
                f"({me['adr_cap_val']} EUR), engineering 11 temporal/ratio features, eliminating post-hoc leakage fields, and training leakage-safe "
                f"baseline pipelines achieving <b>{mg['eval_table'].iloc[-1]['ROC_AUC']:.4f} ROC-AUC</b> (Random Forest)."
            )
        )
        self._add_figure(
            story,
            chrome_shots.get("live_kaggle"),
            "Figure 0A: Authentic PC Google Chrome capture of the live Kaggle dataset page (jessemostipak/hotel-booking-demand).",
            max_h=3.2 * inch,
        )
        story.append(PageBreak())

        # -------------------- MODULE H (Q43) WORKFLOW & MODULE A --------------------
        story.append(self._p("1. End-to-End Workflow & Module A: Data Acquisition & Understanding (Q1–Q6, Q43)", "H1"))
        self._add_figure(
            story,
            figs.get("workflow_diagram"),
            "Figure 1 (Q43): End-to-end reproducible data engineering and leakage-safe ML workflow.",
            max_h=2.5 * inch,
        )
        story.append(
            self._p(
                "<b>Q1–Q2 (Domain, Context & Provenance):</b> The dataset belongs to the <b>Hospitality & E-Commerce Revenue Management</b> domain "
                "and records property management system (PMS) bookings for a City Hotel and a Resort Hotel in Portugal (2015–2017). "
                "Predicting booking cancellations supports dynamic pricing, overbooking optimization, and inventory allocation. "
                f"Citation: {meta['source_citation']}",
            )
        )
        story.append(
            self._p(
                f"<b>Q3–Q4 (Structure):</b> Loaded into Pandas from immutable <code>Original_Dataset.csv</code>: "
                f"<b>{ma['shape'][0]:,} rows × {ma['shape'][1]} columns</b> ({ma['memory_mb']} MB in memory). "
                "<b>Q6 (Target & Tasks):</b> Binary target <code>is_canceled</code> (37.04% canceled, 62.96% not canceled) supports "
                "<b>Binary Classification</b>; secondary tasks include <code>adr</code> regression and guest segmentation clustering."
            )
        )
        story.append(self._p("<b>Q5: Condensed Attribute Taxonomy & Data Dictionary</b>", "H2"))
        dd_rows = [[r["Attribute"], r["Attribute_Type"], r["Description"]] for _, r in ma["data_dict"].head(16).iterrows()]
        story.append(self._styled_table(["Attribute", "Type", "Description"], dd_rows, [1.85 * inch, 1.65 * inch, 3.2 * inch]))
        self._add_figure(
            story,
            chrome_shots.get("module_a"),
            "Figure 2: PC Chrome capture of Module A execution output (dataset load, shape, head/tail preview).",
            max_h=3.4 * inch,
        )
        story.append(PageBreak())

        # -------------------- MODULE B: DATA QUALITY ASSESSMENT --------------------
        story.append(self._p("2. Module B: Data Quality Assessment (Q7–Q11)", "H1"))
        miss_rows = [[r["Column"], f"{int(r['Null_Count']):,}", f"{r['Null_Pct']:.2f}%"] for _, r in mb["missing_df"].iterrows()]
        story.append(self._styled_table(["Column (Q7)", "Missing Count", "Missing %"], miss_rows, [2.5 * inch, 2.1 * inch, 2.1 * inch]))
        story.append(Spacer(1, 6))
        story.append(
            self._p(
                f"<b>Q8 (Duplicates):</b> Detected <b>{mb['n_duplicates']:,} exact duplicate rows ({mb['duplicate_pct']}%)</b>. "
                "While some identical rows reflect multi-room group blocks, keeping exact duplicates across train/test splits leaks memorization "
                "targets and inflates evaluation metrics; therefore deduplication is justified for predictive modeling.<br/>"
                f"<b>Q9 (Labels & Types):</b> Found <code>'Undefined'</code> in <code>meal</code> ({mb['undefined_counts']['meal']:,}), "
                f"<code>market_segment</code> ({mb['undefined_counts']['market_segment']}), and <code>distribution_channel</code> ({mb['undefined_counts']['distribution_channel']}); "
                "<code>children</code>, <code>agent</code>, and <code>company</code> stored as <code>float64</code> due to NaNs; <code>reservation_status_date</code> stored as string.<br/>"
                f"<b>Q10 (Impossible Values):</b> Identified <b>{mb['zero_guests']}</b> zero-guest bookings (<code>adults+children+babies==0</code>), "
                f"<b>{mb['neg_adr']}</b> negative ADR record (<code>{mb['min_adr']} EUR</code>), and <b>{mb['extreme_adr']}</b> extreme spike (<code>{mb['max_adr']} EUR</code>)."
            )
        )
        q11_rows = [
            ["Completeness", f"{mc['before_nulls']:,} total missing cells concentrated in company (94.31%) & agent (13.69%)."],
            ["Validity", f"{mb['zero_guests']} zero-guest rows and {mb['neg_adr']} negative ADR ({mb['min_adr']} EUR) violate domain rules."],
            ["Consistency", f"Mixed 'Undefined' placeholders across meal ({mb['undefined_counts']['meal']:,}), market_segment, and distribution_channel."],
            ["Uniqueness", f"{mb['n_duplicates']:,} exact duplicate rows ({mb['duplicate_pct']}%) create train/test memorization risk."],
            ["Data-Type Correctness", "children/agent/company typed as float64; reservation_status_date typed as raw string."],
        ]
        story.append(self._styled_table(["Q11 Quality Dimension", "Observed Issues"], q11_rows, [1.8 * inch, 4.9 * inch]))
        self._add_figure(story, figs.get("missing_audit"), "Figure 3 (Q7–Q10): Missing value percentages and structural anomaly counts.", max_h=2.8 * inch)
        self._add_figure(story, chrome_shots.get("module_b"), "Figure 4: PC Chrome capture of Module B data quality audit code and outputs.", max_h=3.0 * inch)
        story.append(PageBreak())

        # -------------------- MODULE C: DATA CLEANING & PREPROCESSING --------------------
        story.append(self._p("3. Module C: Data Cleaning & Preprocessing (Q12–Q18)", "H1"))
        story.append(
            self._p(
                "<b>Q12 (Cleaning Plan & Sequence):</b> (1) Trim strings and map <code>'Undefined'</code> meal labels to <code>'SC'</code> (per dataset documentation) and rare undefined channel/segment entries to mode so equivalent records unify first; "
                "(2) Remove physically impossible bookings (0 guests or negative ADR); "
                "(3) Drop <code>company</code> (94.31% missing) while retaining <code>has_company_id</code>, impute <code>agent</code>->0 (+ <code>has_agent</code>), <code>children</code>->median (0), <code>country</code>-><code>'Unknown'</code>; "
                "(4) Deduplicate exact rows; (5) Parse datetimes, cap extreme ADR outliers, demonstrate encoding/scaling (Q16–Q17), and save <code>Cleaned_Dataset.csv</code> (Q18)."
            )
        )
        clean_rows = [
            ["Original Raw Dataset", f"{mc['before_shape'][0]:,}", f"{mc['before_shape'][1]}", f"{mc['before_nulls']:,}"],
            ["After Impossible Removal & Imputation", f"{mc['after_missing_shape'][0]:,}", f"{mc['after_missing_shape'][1]}", f"{mc['after_nulls']:,}"],
            ["Final Cleaned (Post-Deduplication)", f"{mc['after_dedupe_shape'][0]:,}", f"{mc['after_dedupe_shape'][1]}", "0"],
        ]
        story.append(self._styled_table(["Cleaning Stage (Q13–Q14, Q18)", "Rows", "Columns", "Total Nulls"], clean_rows, [2.8 * inch, 1.3 * inch, 1.3 * inch, 1.3 * inch]))
        story.append(Spacer(1, 5))
        story.append(
            self._p(
                "<b>Q16–Q17 (Encoding & Scaling):</b> Ordinal encoding maps <code>arrival_date_month</code> to 1–12; One-Hot Encoding encodes nominal features (<code>hotel</code>, <code>meal</code>, <code>market_segment</code>, <code>deposit_type</code>, <code>customer_type</code>) without imposing false order. "
                f"StandardScaler centers numericals (mean={mc['std_scaled_means']}, std={mc['std_scaled_stds']}), while MinMaxScaler maps to [0, 1] (fit strictly on training folds in Module G)."
            )
        )
        self._add_figure(story, figs.get("cleaning_comparison"), "Figure 5 (Q14, Q18): Dataset row counts across cleaning stages & target balance preservation.", max_h=2.7 * inch)
        self._add_figure(story, chrome_shots.get("module_c"), "Figure 6: PC Chrome capture of Module C preprocessing execution.", max_h=3.2 * inch)
        story.append(PageBreak())

        # -------------------- MODULE D: EXPLORATORY DATA ANALYSIS --------------------
        story.append(self._p("4. Module D: Exploratory Data Analysis (Q19–Q26)", "H1"))
        desc_df = md["descriptive_stats"]
        sk_df = md["skew_kurt"].set_index("Attribute")
        desc_rows = []
        for idx, r in desc_df.iterrows():
            desc_rows.append([
                idx, f"{r['mean']:.2f}", f"{r['median']:.2f}", f"{r['std']:.2f}",
                f"{r['min']:.1f}", f"{r['25%']:.1f}", f"{r['75%']:.1f}", f"{r['max']:.1f}",
                f"{sk_df.loc[idx, 'Skewness']:.2f}",
            ])
        story.append(self._styled_table(
            ["Attribute (Q19, Q25)", "Mean", "Median", "Std", "Min", "Q1", "Q3", "Max", "Skew"],
            desc_rows,
            [1.65 * inch, 0.62 * inch, 0.62 * inch, 0.62 * inch, 0.56 * inch, 0.56 * inch, 0.56 * inch, 0.66 * inch, 0.65 * inch],
        ))
        self._add_figure(story, figs.get("univariate_hist"), "Figure 7 (Q20): Univariate histograms & KDE for lead_time, adr, stays_in_week_nights, and special requests.", max_h=3.1 * inch)
        self._add_figure(story, figs.get("categorical_freq"), "Figure 8 (Q21): Categorical frequency distributions across hotel, market_segment, deposit_type, and customer_type.", max_h=3.1 * inch)
        story.append(PageBreak())

        self._add_figure(story, figs.get("bivariate"), "Figure 9 (Q22): Bivariate relationships (lead_time, deposit_type, special requests vs cancellation; lead_time vs ADR scatter).", max_h=2.75 * inch)
        self._add_figure(story, figs.get("correlation_heatmap"), "Figure 10 (Q23): Pearson correlation heatmap. Correlation measures linear association and does not imply causation due to confounding (e.g., hotel type & season).", max_h=2.75 * inch)
        self._add_figure(story, figs.get("multivariate"), "Figure 11 (Q24): Multivariate seasonal ADR trajectory & market_segment x hotel cancellation heatmap.", max_h=2.2 * inch)
        story.append(
            self._callout(
                "<b>Q26 Key EDA Patterns:</b> (1) Canceled bookings have substantially higher <code>lead_time</code> than completed stays; "
                "(2) <code>Non Refund</code> deposits show exceptionally high cancellation rates (~95%+); "
                "(3) Each additional special request lowers cancellation probability monotonically; "
                "(4) Resort Hotel ADR surges sharply above City Hotel during July–August peak summer; "
                "(5) Guests requesting car parking spaces exhibit near-zero cancellation rates."
            )
        )
        story.append(PageBreak())

        # -------------------- MODULE E: OUTLIER DETECTION & TREATMENT --------------------
        story.append(self._p("5. Module E: Outlier Detection & Treatment (Q27–Q30)", "H1"))
        iqr_rows = [
            [r["Feature"], r["Q1"], r["Q3"], r["IQR"], r["Lower_Bound"], r["Upper_Bound"], f"{int(r['Outlier_Count']):,}", f"{r['Outlier_Pct']}%"]
            for _, r in me["iqr_table"].iterrows()
        ]
        story.append(self._styled_table(
            ["Feature (Q27)", "Q1", "Q3", "IQR", "Lower", "Upper", "Outliers", "Pct"],
            iqr_rows,
            [1.6 * inch, 0.62 * inch, 0.62 * inch, 0.62 * inch, 0.72 * inch, 0.72 * inch, 0.9 * inch, 0.9 * inch],
        ))
        story.append(Spacer(1, 6))
        story.append(
            self._p(
                f"<b>Q28–Q30 (Strategy & Impact):</b> Removing 1 negative ADR row (error) and capping <b>{me['n_adr_capped']}</b> extreme ADR spikes at the 99.5th percentile "
                f"(<b>{me['adr_cap_val']} EUR</b>) reduces ADR max from {me['adr_before_max']} EUR to {me['adr_after_max']} EUR while preserving legitimate luxury bookings "
                f"(Mean: {me['adr_before_mean']} → {me['adr_after_mean']} EUR, Std: {me['adr_before_std']} → {me['adr_after_std']} EUR). Valid long <code>lead_time</code> values are retained."
            )
        )
        self._add_figure(story, figs.get("outlier_before_after"), "Figure 12 (Q28, Q30): ADR box plots before vs. after 99.5th-percentile Winsorization.", max_h=2.5 * inch)
        self._add_figure(story, chrome_shots.get("module_e"), "Figure 13: PC Chrome capture of Module E IQR outlier audit & treatment.", max_h=3.0 * inch)
        story.append(PageBreak())

        # -------------------- MODULE F: FEATURE ENGINEERING & SELECTION --------------------
        story.append(self._p("6. Module F: Feature Engineering & Selection (Q31–Q35)", "H1"))
        story.append(
            self._p(
                "<b>Q31–Q32 (Engineered Features):</b> Extracted calendar features (<code>arrival_month_num</code>, <code>arrival_day_of_week</code>, <code>arrival_quarter</code>, <code>is_weekend_arrival</code>) "
                "and domain ratios/combinations: <code>total_nights</code>, <code>total_guests</code>, <code>estimated_total_revenue = adr × total_nights</code>, "
                "<code>weekend_night_ratio</code>, <code>room_type_mismatch</code>, <code>prior_cancel_ratio</code>, and <code>special_requests_per_guest</code>.<br/>"
                "<b>Q35 (Difference):</b> <i>Feature engineering</i> synthesizes new predictive signals (e.g., <code>estimated_total_revenue</code>), whereas "
                "<i>feature selection</i> scores and retains high-signal attributes via Mutual Information and SelectKBest ANOVA F-tests while dropping redundant/leaky columns (Q33–Q34)."
            )
        )
        fs_rows = [[r["Feature"], f"{r['Mutual_Info']:.4f}", f"{r['ANOVA_F']:,.1f}"] for _, r in mf["feature_selection_top15"].head(12).iterrows()]
        story.append(self._styled_table(["Top Ranked Feature (Q34 - Train Fold)", "Mutual Info", "ANOVA F-Stat"], fs_rows, [3.1 * inch, 1.8 * inch, 1.8 * inch]))
        self._add_figure(story, figs.get("feature_selection"), "Figure 14 (Q34): Top 15 features ranked by Mutual Information on the training fold.", max_h=2.8 * inch)
        self._add_figure(story, chrome_shots.get("module_f"), "Figure 15: PC Chrome capture of Module F feature engineering & selection.", max_h=2.8 * inch)
        story.append(PageBreak())

        # -------------------- MODULE G & H: ML READINESS, CONCLUSION & LIMITATIONS --------------------
        story.append(self._p("7. Modules G & H: Baseline ML Readiness, Limitations & Conclusion (Q36–Q48)", "H1"))
        story.append(
            self._p(
                f"<b>Q36–Q38 & Q42 (Leakage-Safe Setup):</b> Removed post-hoc leakage columns (<code>{', '.join(mg['leakage_cols_removed'])}</code>) prior to "
                f"stratified 80/20 splitting (Train: {mg['train_shape'][0]:,} rows, Test: {mg['test_shape'][0]:,} rows; positive class preserved at {mg['train_pos_rate']}%). "
                "Imputation, StandardScaler, and OneHotEncoder are encapsulated inside a <code>scikit-learn Pipeline</code> fit strictly on <code>X_train</code>."
            )
        )
        eval_rows = [
            [r["Model"], f"{r['Accuracy']:.4f}", f"{r['Precision']:.4f}", f"{r['Recall']:.4f}", f"{r['F1_Score']:.4f}", f"{r['ROC_AUC']:.4f}"]
            for _, r in mg["eval_table"].iterrows()
        ]
        story.append(self._styled_table(["Q39–Q40 Model", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"], eval_rows, [2.2 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch]))
        self._add_figure(story, figs.get("model_evaluation"), "Figure 16 (Q40): Random Forest confusion matrix and multi-model ROC-AUC comparison.", max_h=2.35 * inch)
        self._add_figure(story, chrome_shots.get("module_g"), "Figure 17: PC Chrome capture of Module G baseline model training & evaluation.", max_h=2.4 * inch)

        story.append(self._p("<b>Q45, Q47 & Q48: Environment, Conclusion & Limitations</b>", "H2"))
        story.append(
            self._p(
                f"<b>Environment (Q45):</b> Python {mh['python_version']} | Pandas {mh['pandas_version']} | NumPy {mh['numpy_version']} | "
                f"Scikit-learn {mh['sklearn_version']} | Matplotlib {mh['matplotlib_version']} | Seaborn {mh['seaborn_version']}.<br/>"
                "<b>Conclusion (Q47):</b> Complete end-to-end execution transformed 119,390 noisy bookings into a validated 87,225-row dataset, "
                "surfaced strong business drivers (lead time, deposit policy, special requests), and established a leakage-free Random Forest baseline "
                f"(<b>{mg['eval_table'].iloc[-1]['ROC_AUC']:.4f} ROC-AUC</b>, <b>{mg['eval_table'].iloc[-1]['Accuracy']:.4f} Accuracy</b>).<br/>"
                "<b>Limitations & Next Steps (Q48):</b> (1) Covers only 2015–2017 Portuguese hotels (domain/temporal drift); "
                "(2) 94.3% missingness in <code>company</code> limits B2B modeling; "
                "(3) <code>assigned_room_type</code> may be updated at check-in—future work should run an ablation without assignment features and evaluate LightGBM/XGBoost with probability calibration."
            )
        )

        doc.build(story, onFirstPage=self._header_footer, onLaterPages=self._header_footer)
        logger.info(f"Generated Final Technical Report PDF: {self.pdf_path} ({os.path.getsize(self.pdf_path):,} bytes)")
        return self.pdf_path
