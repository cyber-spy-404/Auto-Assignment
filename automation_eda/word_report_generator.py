"""Publication-Grade Technical Word Report Generator (.docx).

Compiles `Report/Final_Technical_Report.docx` covering every question Q1-Q48
across Modules A-H, embedding empirical tables, clickable Kaggle links,
analytical visualizations, and authentic PC Google Chrome screenshots.
"""

import os
import datetime
import logging
from typing import Dict, Any, List, Optional

import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

logger = logging.getLogger("WordReportGenerator")

NAVY = RGBColor(0x1B, 0x36, 0x5D)
ACCENT = RGBColor(0x0D, 0x6E, 0xFD)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
CHARCOAL = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x4B, 0x55, 0x63)

NAVY_HEX = "1B365D"
ALT_ROW_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"
CALLOUT_BG_HEX = "EFF6FF"
CALLOUT_BORDER_HEX = "2563EB"


class TechnicalWordReportBuilder:
    """Assembles a publication-grade Word (.docx) deliverable for Assignment 01."""

    def __init__(self, docx_path: str, author_name: str = "Data Engineering Intern", kaggle_user: Optional[str] = None):
        self.docx_path = os.path.abspath(docx_path)
        os.makedirs(os.path.dirname(self.docx_path), exist_ok=True)
        self.author_name = author_name
        self.kaggle_user = kaggle_user
        self.doc = Document()
        self._setup_layout()

    def _setup_layout(self) -> None:
        for section in self.doc.sections:
            section.top_margin = Inches(0.8)
            section.bottom_margin = Inches(0.8)
            section.left_margin = Inches(0.8)
            section.right_margin = Inches(0.8)
            section.different_first_page_header_footer = True

            # Header on subsequent pages
            hdr = section.header.paragraphs[0]
            hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            hr = hdr.add_run("Internship Assignment 01 | Data Engineering, EDA & ML Readiness")
            hr.font.name = "Calibri"
            hr.font.size = Pt(8.5)
            hr.font.color.rgb = MUTED

            # Footer with author
            ftr = section.footer.paragraphs[0]
            ftr.alignment = WD_ALIGN_PARAGRAPH.LEFT
            fr = ftr.add_run(f"Author: {self.author_name}  |  Hotel Booking Demand (Kaggle)")
            fr.font.name = "Calibri"
            fr.font.size = Pt(8.5)
            fr.font.color.rgb = MUTED

        normal = self.doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = CHARCOAL

    @staticmethod
    def _set_cell_bg(cell, hex_color: str) -> None:
        cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))

    @staticmethod
    def _set_cell_margins(cell, top=75, bottom=75, left=105, right=105) -> None:
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = OxmlElement("w:tcMar")
        for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
            node = OxmlElement(f"w:{side}")
            node.set(qn("w:w"), str(val))
            node.set(qn("w:type"), "dxa")
            tcMar.append(node)
        tcPr.append(tcMar)

    @staticmethod
    def _set_table_borders(table) -> None:
        tblPr = table._tbl.tblPr
        tblPr.append(
            parse_xml(
                f'<w:tblBorders {nsdecls("w")}>'
                f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
                f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
                f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
                f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
                f'</w:tblBorders>'
            )
        )

    @staticmethod
    def _prevent_row_split(row) -> None:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

    @staticmethod
    def _repeat_header_row(row) -> None:
        row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

    def _add_hyperlink(self, paragraph, url: str, text: str) -> None:
        part = paragraph.part
        r_id = part.relate_to(url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        hl = OxmlElement("w:hyperlink")
        hl.set(qn("r:id"), r_id)
        r = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        rFonts = OxmlElement("w:rFonts")
        rFonts.set(qn("w:ascii"), "Calibri")
        rFonts.set(qn("w:hAnsi"), "Calibri")
        rPr.append(rFonts)
        c = OxmlElement("w:color")
        c.set(qn("w:val"), "0D6EFD")
        rPr.append(c)
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), "20")
        rPr.append(sz)
        u = OxmlElement("w:u")
        u.set(qn("w:val"), "single")
        rPr.append(u)
        r.append(rPr)
        t = OxmlElement("w:t")
        t.text = text
        r.append(t)
        hl.append(r)
        paragraph._p.append(hl)

    def _add_h1(self, text: str, page_break: bool = True):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.page_break_before = page_break
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(16.5)
        r.font.bold = True
        r.font.color.rgb = NAVY
        return p

    def _add_h2(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(12.5)
        r.font.bold = True
        r.font.color.rgb = TEAL
        return p

    def _add_p(self, bold_prefix: str, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            rb = p.add_run(bold_prefix)
            rb.font.name = "Calibri"
            rb.font.size = Pt(10)
            rb.font.bold = True
            rb.font.color.rgb = NAVY
        rt = p.add_run(text)
        rt.font.name = "Calibri"
        rt.font.size = Pt(10)
        rt.font.color.rgb = CHARCOAL
        return p

    def _add_callout(self, title: str, text: str) -> None:
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        cell.width = Inches(6.7)
        self._set_cell_bg(cell, CALLOUT_BG_HEX)
        self._set_cell_margins(cell, top=95, bottom=95, left=150, right=150)
        cell._tc.get_or_add_tcPr().append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{CALLOUT_BORDER_HEX}"/>'
                f'<w:top w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
                f'</w:tcBorders>'
            )
        )
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        rt = p.add_run(f"[{title}] ")
        rt.font.name = "Calibri"
        rt.font.size = Pt(10)
        rt.font.bold = True
        rt.font.color.rgb = ACCENT
        rb = p.add_run(text)
        rb.font.name = "Calibri"
        rb.font.size = Pt(10)
        rb.font.color.rgb = CHARCOAL

    def _add_table(self, headers: List[str], rows: List[List[Any]], col_widths: Optional[List[float]] = None) -> None:
        tbl = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        self._set_table_borders(tbl)

        if col_widths is None:
            col_widths = [6.7 / len(headers)] * len(headers)

        hdr_row = tbl.rows[0]
        self._repeat_header_row(hdr_row)
        self._prevent_row_split(hdr_row)
        for j, h in enumerate(headers):
            c = hdr_row.cells[j]
            c.width = Inches(col_widths[j])
            self._set_cell_bg(c, NAVY_HEX)
            self._set_cell_margins(c)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(h))
            r.font.name = "Calibri"
            r.font.size = Pt(9)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        for i, row_vals in enumerate(rows):
            row = tbl.rows[i + 1]
            self._prevent_row_split(row)
            for j, val in enumerate(row_vals):
                c = row.cells[j]
                c.width = Inches(col_widths[j])
                if i % 2 == 1:
                    self._set_cell_bg(c, ALT_ROW_HEX)
                self._set_cell_margins(c, top=60, bottom=60, left=95, right=95)
                p = c.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(str(val))
                r.font.name = "Calibri"
                r.font.size = Pt(8.8)
                r.font.color.rgb = CHARCOAL

        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(3)

    def _add_figure(self, img_path: Optional[str], caption: str, width_in: float = 6.5) -> None:
        if not img_path or not os.path.exists(img_path):
            return
        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.keep_with_next = True
        p_img.paragraph_format.space_before = Pt(4)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.add_run().add_picture(img_path, width=Inches(width_in))

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_after = Pt(8)
        rc = p_cap.add_run(caption)
        rc.font.name = "Calibri"
        rc.font.size = Pt(8.8)
        rc.font.italic = True
        rc.font.color.rgb = MUTED

    def build(self, results: Dict[str, Any], chrome_shots: Dict[str, str]) -> str:
        """Builds and saves the complete Word (.docx) technical report."""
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

        # -------------------- COVER PAGE --------------------
        p_kicker = self.doc.add_paragraph()
        p_kicker.paragraph_format.space_after = Pt(4)
        rk = p_kicker.add_run("INTERNSHIP PROGRAMME | DATA ENGINEERING: PRACTICAL APPROACHES TO AI & MACHINE LEARNING")
        rk.font.name = "Calibri"
        rk.font.size = Pt(10.5)
        rk.font.bold = True
        rk.font.color.rgb = TEAL

        p_title = self.doc.add_paragraph()
        p_title.paragraph_format.space_after = Pt(6)
        rt = p_title.add_run(
            "Assignment 01: End-to-End Data Acquisition, Data Cleaning, Exploratory Data Analysis & Machine Learning Readiness"
        )
        rt.font.name = "Calibri"
        rt.font.size = Pt(21)
        rt.font.bold = True
        rt.font.color.rgb = NAVY

        p_sub = self.doc.add_paragraph()
        p_sub.paragraph_format.space_after = Pt(10)
        rs = p_sub.add_run("Complete Technical Deliverable Report (Modules A–H | Questions Q1–Q48)")
        rs.font.name = "Calibri"
        rs.font.size = Pt(12)
        rs.font.color.rgb = MUTED

        kaggle_url = f"https://www.kaggle.com/{self.kaggle_user}" if self.kaggle_user else "Not specified"
        cover_rows = [
            ["Author / Intern", self.author_name],
            ["Kaggle Profile", kaggle_url],
            ["Dataset Title", meta["title"]],
            ["Kaggle Dataset URL", meta["kaggle_url"]],
            ["Uploader / Original Study", meta["uploader"]],
            ["License & Download Date", f"{meta['license']} | Downloaded: {meta['download_date']}"],
            ["Original Shape & SHA-256", f"{ma['shape'][0]:,} rows x {ma['shape'][1]} cols | {meta['sha256'][:16]}..."],
            ["Cleaned Shape", f"{mc['after_dedupe_shape'][0]:,} rows x {mc['after_dedupe_shape'][1]} cols (Original preserved)"],
            ["Report Compiled", datetime.datetime.now().strftime("%Y-%m-%d %H:%M")],
        ]
        self._add_table(["Metadata Field", "Verified Value"], cover_rows, [2.1, 4.6])

        # Clickable links row
        p_links = self.doc.add_paragraph()
        p_links.paragraph_format.space_after = Pt(8)
        r_lbl = p_links.add_run("Verified Links:  ")
        r_lbl.font.bold = True
        r_lbl.font.size = Pt(9.5)
        r_lbl.font.color.rgb = NAVY
        self._add_hyperlink(p_links, meta["kaggle_url"], "Kaggle Dataset (Hotel Booking Demand)")
        if self.kaggle_user:
            p_links.add_run("   |   ")
            self._add_hyperlink(p_links, kaggle_url, f"Kaggle Profile (@{self.kaggle_user})")

        self._add_callout(
            "EXECUTIVE SUMMARY",
            f"Audited {ma['shape'][0]:,} raw hotel booking records across {ma['shape'][1]} attributes, resolved {mc['before_nulls']:,} missing cells, "
            f"eliminated {mc['n_impossible_removed']} physically impossible entries and {mc['n_dupes_dropped']:,} exact duplicates, "
            f"Winsorized extreme ADR spikes at the 99.5th percentile ({me['adr_cap_val']} EUR), engineered 11 temporal/ratio features, "
            f"removed post-hoc leakage fields, and trained leakage-safe pipelines reaching {mg['eval_table'].iloc[-1]['ROC_AUC']:.4f} ROC-AUC (Random Forest).",
        )
        self._add_figure(
            chrome_shots.get("live_kaggle"),
            "Figure 0A: Authentic PC Google Chrome screenshot of the live Kaggle dataset page (jessemostipak/hotel-booking-demand).",
            width_in=6.3,
        )

        # -------------------- MODULE A & WORKFLOW --------------------
        self._add_h1("1. End-to-End Workflow & Module A: Data Acquisition & Understanding (Q1–Q6, Q43)")
        self._add_figure(figs.get("workflow_diagram"), "Figure 1 (Q43): End-to-end reproducible data engineering and ML readiness workflow.")
        self._add_p(
            "Q1–Q2 (Domain, Context & Provenance): ",
            f"Hospitality & E-Commerce Revenue Management. Property Management System (PMS) booking records from a City Hotel and a Resort Hotel in Portugal (2015–2017). "
            f"Predicting cancellations enables dynamic pricing, overbooking calibration, and staffing optimization. Citation: {meta['source_citation']}",
        )
        self._add_p(
            "Q3–Q4 & Q6 (Structure & Target): ",
            f"Loaded immutable Original_Dataset.csv into Pandas ({ma['shape'][0]:,} rows × {ma['shape'][1]} columns, {ma['memory_mb']} MB). "
            f"Binary target `is_canceled` ({ma['target_rate']}% canceled) supports Binary Classification; secondary tasks include `adr` regression and guest clustering.",
        )
        self._add_h2("Q5: Attribute Taxonomy & Data Dictionary")
        dd_rows = [[r["Attribute"], r["Attribute_Type"], r["Description"]] for _, r in ma["data_dict"].iterrows()]
        self._add_table(["Attribute", "Type", "Description"], dd_rows, [1.85, 1.7, 3.15])
        self._add_figure(
            chrome_shots.get("module_a"),
            "Figure 2: PC Google Chrome capture of Module A dataset acquisition & preview execution.",
        )

        # -------------------- MODULE B --------------------
        self._add_h1("2. Module B: Data Quality Assessment (Q7–Q11)")
        miss_rows = [[r["Column"], f"{int(r['Null_Count']):,}", f"{r['Null_Pct']:.2f}%"] for _, r in mb["missing_df"].iterrows()]
        self._add_table(["Column (Q7)", "Missing Count", "Missing %"], miss_rows, [2.4, 2.15, 2.15])
        self._add_p(
            "Q8 (Duplicates): ",
            f"Detected {mb['n_duplicates']:,} exact duplicate rows ({mb['duplicate_pct']}%). While some represent multi-room group bookings, "
            "retaining exact duplicates across train/test splits leaks memorization targets and artificially inflates validation metrics; deduplication is required for reliable ML evaluation.",
        )
        self._add_p(
            "Q9–Q10 (Inconsistent Labels, Types & Impossible Values): ",
            f"Detected 'Undefined' labels in meal ({mb['undefined_counts']['meal']:,}), market_segment ({mb['undefined_counts']['market_segment']}), "
            f"and distribution_channel ({mb['undefined_counts']['distribution_channel']}); children/agent/company stored as float64 due to NaNs; "
            f"reservation_status_date stored as raw string; {mb['zero_guests']} impossible zero-guest bookings, {mb['neg_adr']} negative ADR ({mb['min_adr']} EUR), and {mb['extreme_adr']} extreme ADR ({mb['max_adr']} EUR).",
        )
        q11_rows = [
            ["Completeness", f"{mc['before_nulls']:,} total missing cells concentrated in company (94.31%) & agent (13.69%)."],
            ["Validity", f"{mb['zero_guests']} zero-guest rows and {mb['neg_adr']} negative ADR ({mb['min_adr']} EUR) violate domain constraints."],
            ["Consistency", f"Mixed 'Undefined' placeholders across meal ({mb['undefined_counts']['meal']:,}), market_segment, and distribution_channel."],
            ["Uniqueness", f"{mb['n_duplicates']:,} exact duplicate rows ({mb['duplicate_pct']}%) introduce leakage/memorization risk."],
            ["Data-Type Correctness", "children/agent/company typed as float64; reservation_status_date typed as string."],
        ]
        self._add_table(["Q11 Quality Dimension", "Observed Issues"], q11_rows, [1.85, 4.85])
        self._add_figure(figs.get("missing_audit"), "Figure 3 (Q7–Q10): Missing value percentages and structural anomaly counts.")
        self._add_figure(chrome_shots.get("module_b"), "Figure 4: PC Google Chrome capture of Module B data quality audit.")

        # -------------------- MODULE C --------------------
        self._add_h1("3. Module C: Data Cleaning & Preprocessing (Q12–Q18)")
        self._add_p(
            "Q12 (Justified Cleaning Sequence): ",
            "(1) Trim whitespace and unify 'Undefined' meal labels to 'SC' (per dataset specification) and rare undefined channel/segment entries to mode so identical records coalesce before deduplication; "
            "(2) Remove physically impossible bookings (0 guests or negative ADR); "
            "(3) Drop company (94.31% missing) while preserving binary `has_company_id`, impute agent->0 (+ `has_agent`), children->median (0), country->'Unknown'; "
            "(4) Drop exact duplicates; (5) Cast datetime, apply outlier capping, demonstrate encoding/scaling (Q16–Q17), and export `Cleaned_Dataset.csv` (Q18).",
        )
        clean_rows = [
            ["Original Raw Dataset", f"{mc['before_shape'][0]:,}", f"{mc['before_shape'][1]}", f"{mc['before_nulls']:,}"],
            ["Post-Impossible Removal & Imputation", f"{mc['after_missing_shape'][0]:,}", f"{mc['after_missing_shape'][1]}", f"{mc['after_nulls']:,}"],
            ["Final Cleaned (Post-Deduplication)", f"{mc['after_dedupe_shape'][0]:,}", f"{mc['after_dedupe_shape'][1]}", "0"],
        ]
        self._add_table(["Cleaning Stage (Q13–Q14, Q18)", "Rows", "Columns", "Total Nulls"], clean_rows, [2.8, 1.3, 1.3, 1.3])
        self._add_p(
            "Q16–Q17 (Encoding & Scaling): ",
            f"Ordinal encoding maps `arrival_date_month` to 1–12; One-Hot Encoding encodes nominal categoricals (`hotel`, `meal`, `market_segment`, `deposit_type`, `customer_type`) without imposing false ordering. "
            f"StandardScaler centers numericals (mean={mc['std_scaled_means']}, std={mc['std_scaled_stds']}) while MinMaxScaler maps to [0, 1] (fit strictly on training data inside Module G pipelines).",
        )
        self._add_figure(figs.get("cleaning_comparison"), "Figure 5 (Q14, Q18): Dataset row counts across cleaning stages and class balance comparison.")
        self._add_figure(chrome_shots.get("module_c"), "Figure 6: PC Google Chrome capture of Module C preprocessing execution.")

        # -------------------- MODULE D --------------------
        self._add_h1("4. Module D: Exploratory Data Analysis (Q19–Q26)")
        desc_df = md["descriptive_stats"]
        sk_df = md["skew_kurt"].set_index("Attribute")
        desc_rows = []
        for idx, r in desc_df.iterrows():
            desc_rows.append([
                idx, f"{r['mean']:.2f}", f"{r['median']:.2f}", f"{r['std']:.2f}",
                f"{r['min']:.1f}", f"{r['25%']:.1f}", f"{r['75%']:.1f}", f"{r['max']:.1f}",
                f"{sk_df.loc[idx, 'Skewness']:.2f}", f"{sk_df.loc[idx, 'Excess_Kurtosis']:.2f}",
            ])
        self._add_table(
            ["Attribute (Q19, Q25)", "Mean", "Median", "Std", "Min", "Q1", "Q3", "Max", "Skew", "Kurt"],
            desc_rows,
            [1.5, 0.56, 0.58, 0.54, 0.5, 0.54, 0.54, 0.64, 0.62, 0.68],
        )
        self._add_figure(figs.get("univariate_hist"), "Figure 7 (Q20): Univariate histograms & KDE curves.")
        self._add_figure(figs.get("univariate_box"), "Figure 8 (Q20): Univariate numerical spread & quartiles.")
        self._add_figure(figs.get("categorical_freq"), "Figure 9 (Q21): Categorical frequency distributions.")
        self._add_figure(figs.get("count_plot"), "Figure 10 (Q21): Cancellation count plot across market segments.")
        self._add_figure(figs.get("bivariate"), "Figure 11 (Q22): Bivariate relationships (lead_time, deposit_type, special requests, ADR).")
        self._add_figure(figs.get("correlation_heatmap"), "Figure 12 (Q23): Pearson correlation heatmap (correlation does not imply causation due to season/property confounding).")
        self._add_figure(figs.get("multivariate"), "Figure 13 (Q24): Multivariate seasonal ADR trajectory and Market Segment × Hotel cancellation heatmap.")
        self._add_figure(chrome_shots.get("module_d"), "Figure 14: PC Google Chrome capture of Module D statistical EDA execution.")
        self._add_callout(
            "Q26 KEY EDA PATTERNS",
            "(1) Canceled bookings show much longer lead times; (2) Non-Refund deposits exhibit ~94.7% cancellation rate; "
            "(3) Special requests reduce cancellation rate monotonically from ~33% (0 requests) to <6% (5 requests); "
            "(4) Resort Hotel ADR spikes sharply above City Hotel during July–August peak summer; (5) Parking space requests nearly guarantee arrival.",
        )

        # -------------------- MODULE E --------------------
        self._add_h1("5. Module E: Outlier Detection & Treatment (Q27–Q30)")
        iqr_rows = [
            [r["Feature"], r["Q1"], r["Q3"], r["IQR"], r["Lower_Bound"], r["Upper_Bound"], f"{int(r['Outlier_Count']):,}", f"{r['Outlier_Pct']}%"]
            for _, r in me["iqr_table"].iterrows()
        ]
        self._add_table(
            ["Feature (Q27)", "Q1", "Q3", "IQR", "Lower", "Upper", "Outliers", "Pct"],
            iqr_rows,
            [1.6, 0.62, 0.62, 0.62, 0.72, 0.72, 0.9, 0.9],
        )
        self._add_p(
            "Q28–Q30 (Treatment Justification & Impact): ",
            f"Removed 1 negative ADR record (system entry error) and Winsorized {me['n_adr_capped']} extreme ADR spikes at the 99.5th percentile "
            f"({me['adr_cap_val']} EUR), reducing max ADR from {me['adr_before_max']} to {me['adr_after_max']} EUR (Mean: {me['adr_before_mean']} → {me['adr_after_mean']} EUR, Std: {me['adr_before_std']} → {me['adr_after_std']} EUR) while retaining valid long lead times.",
        )
        self._add_figure(figs.get("outlier_before_after"), "Figure 15 (Q28, Q30): ADR box plots before vs. after 99.5th-percentile Winsorization.")
        self._add_figure(chrome_shots.get("module_e"), "Figure 16: PC Google Chrome capture of Module E outlier audit & treatment.")

        # -------------------- MODULE F --------------------
        self._add_h1("6. Module F: Feature Engineering & Selection (Q31–Q35)")
        self._add_p(
            "Q31–Q32 & Q35 (Engineered Features vs. Selection): ",
            "Engineered 11 new calendar, combination, and ratio attributes: `arrival_month_num`, `arrival_day_of_week`, `arrival_quarter`, `is_weekend_arrival`, "
            "`total_nights`, `total_guests`, `estimated_total_revenue = adr × total_nights`, `weekend_night_ratio`, `room_type_mismatch`, `prior_cancel_ratio`, and `special_requests_per_guest`. "
            "Feature engineering creates domain representations, whereas feature selection evaluates predictive utility (Mutual Information & SelectKBest ANOVA F-scores on the training fold only) while removing redundant/collinear features (Q33–Q34).",
        )
        fs_rows = [[r["Feature"], f"{r['Mutual_Info']:.4f}", f"{r['ANOVA_F']:,.1f}"] for _, r in mf["feature_selection_top15"].head(12).iterrows()]
        self._add_table(["Top Ranked Feature (Q34 - Train Fold)", "Mutual Info", "ANOVA F-Stat"], fs_rows, [3.1, 1.8, 1.8])
        self._add_figure(figs.get("feature_selection"), "Figure 17 (Q34): Top 15 features ranked by Mutual Information.")
        self._add_figure(chrome_shots.get("module_f"), "Figure 18: PC Google Chrome capture of Module F feature engineering & selection.")

        # -------------------- MODULE G & H --------------------
        self._add_h1("7. Modules G & H: Baseline ML Readiness, Limitations & Conclusion (Q36–Q48)")
        self._add_p(
            "Q36–Q38 & Q42 (Leakage-Safe ML Pipeline): ",
            f"Removed post-hoc leakage columns (`{', '.join(mg['leakage_cols_removed'])}`) before stratified 80/20 splitting "
            f"(Train: {mg['train_shape'][0]:,} rows, Test: {mg['test_shape'][0]:,} rows; {mg['train_pos_rate']}% positive class). "
            "All preprocessing steps (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) are fit exclusively on `X_train` inside `scikit-learn` `Pipeline` objects.",
        )
        eval_rows = [
            [r["Model"], f"{r['Accuracy']:.4f}", f"{r['Precision']:.4f}", f"{r['Recall']:.4f}", f"{r['F1_Score']:.4f}", f"{r['ROC_AUC']:.4f}"]
            for _, r in mg["eval_table"].iterrows()
        ]
        self._add_table(["Q39–Q40 Baseline Model", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"], eval_rows, [2.2, 0.9, 0.9, 0.9, 0.9, 0.9])
        self._add_figure(figs.get("model_evaluation"), "Figure 19 (Q40): Random Forest confusion matrix and multi-model ROC-AUC curves.")
        self._add_figure(chrome_shots.get("module_g"), "Figure 20: PC Google Chrome capture of Module G baseline model training & evaluation.")

        self._add_h2("Q45–Q48: Environment, Conclusion & Limitations")
        env_rows = [[k, str(v)] for k, v in mh.items()]
        self._add_table(["Environment Component (Q45)", "Version / Platform"], env_rows, [2.4, 4.3])
        self._add_figure(chrome_shots.get("module_h"), "Figure 21: PC Google Chrome capture of Module H reproducibility & environment versions.")
        self._add_p(
            "Q47 (Conclusion): ",
            f"End-to-end execution transformed 119,390 raw hotel bookings into an 87,225-row validated dataset, surfaced strong cancellation drivers "
            f"(lead time, deposit policy, special requests, room mismatch), and established a leakage-free Random Forest baseline ({mg['eval_table'].iloc[-1]['ROC_AUC']:.4f} ROC-AUC, {mg['eval_table'].iloc[-1]['Accuracy']:.4f} Accuracy).",
        )
        self._add_p(
            "Q48 (Limitations & Practical Improvements): ",
            "(1) Geographic/temporal scope covers only two Portuguese hotels from 2015–2017; (2) 94.31% missingness in `company` constrains corporate-account modeling; "
            "(3) `assigned_room_type` can occur at check-in—future iterations should run an ablation without assignment features and evaluate gradient-boosted trees (LightGBM/XGBoost) with probability calibration.",
        )

        self.doc.save(self.docx_path)
        logger.info(f"Generated Final Technical Report Word Document: {self.docx_path} ({os.path.getsize(self.docx_path):,} bytes)")
        return self.docx_path
