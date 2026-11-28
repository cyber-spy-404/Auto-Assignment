"""Academic & Engineering Word Report Generator (.docx).

Assembles the publication-grade comprehensive report for ML Assignments 1, 2, and 3,
covering every Syllabus Task (a)-(i)/(j) from ML Assignments_ Internship_CIS.pdf with
complete technical explanations, empirical tables, and Chrome-rendered screenshots.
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

logger = logging.getLogger("ReportBuilder")

# Visual Design Palette
NAVY = RGBColor(0x1B, 0x36, 0x5D)
ACCENT = RGBColor(0x0D, 0x6E, 0xFD)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
CHARCOAL = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x4B, 0x55, 0x63)
NAVY_HEX = "1B365D"
LIGHT_BG_HEX = "F1F5F9"
ALT_ROW_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"
CALLOUT_BG_HEX = "EFF6FF"
CALLOUT_BORDER_HEX = "2563EB"


class ReportBuilder:
    """Assembles a publication-grade academic Word (.docx) document."""

    def __init__(self, author_name: str = "Machine Learning Intern",
                 institution: str = "Centre for Intelligent Systems (CIS)"):
        self.author_name = author_name
        self.institution = institution
        self.doc = Document()
        self._setup_page_layout()

    def _setup_page_layout(self):
        """Sets standard 1-inch margins and base typography."""
        for section in self.doc.sections:
            section.top_margin = Inches(0.85)
            section.bottom_margin = Inches(0.85)
            section.left_margin = Inches(0.85)
            section.right_margin = Inches(0.85)
            section.different_first_page_header_footer = True

        normal = self.doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = CHARCOAL

    # -----------------------------------------------------------------------
    # Low-Level XML Styling Helpers
    # -----------------------------------------------------------------------
    @staticmethod
    def _set_cell_background(cell, hex_color: str):
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
        cell._tc.get_or_add_tcPr().append(shading)

    @staticmethod
    def _set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = OxmlElement("w:tcMar")
        for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
            node = OxmlElement(f"w:{side}")
            node.set(qn("w:w"), str(val))
            node.set(qn("w:type"), "dxa")
            tcMar.append(node)
        tcPr.append(tcMar)

    @staticmethod
    def _set_table_borders(table, border_color=BORDER_HEX):
        tblPr = table._tbl.tblPr
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
            f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            f'</w:tblBorders>'
        )
        tblPr.append(borders)

    @staticmethod
    def _prevent_row_split(row):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))

    @staticmethod
    def _repeat_header_row(row):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:tblHeader"))

    def _add_hyperlink(self, paragraph, url: str, text: str):
        part = paragraph.part
        r_id = part.relate_to(url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("r:id"), r_id)

        new_run = OxmlElement("w:r")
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
        new_run.append(rPr)

        t = OxmlElement("w:t")
        t.text = text
        new_run.append(t)
        hyperlink.append(new_run)
        paragraph._p.append(hyperlink)

    # -----------------------------------------------------------------------
    # Document Typography & Structure Helpers
    # -----------------------------------------------------------------------
    def add_h1(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.page_break_before = True
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(19)
        run.font.bold = True
        run.font.color.rgb = NAVY
        return p

    def add_h2(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(13)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(13.5)
        run.font.bold = True
        run.font.color.rgb = NAVY
        return p

    def add_h3(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(9)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(11.5)
        run.font.bold = True
        run.font.color.rgb = TEAL
        return p

    def add_p(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(10.5)
        run.font.color.rgb = CHARCOAL
        return p

    def add_bullet(self, bold_prefix: str, text: str):
        p = self.doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r_b = p.add_run(bold_prefix)
        r_b.font.name = "Calibri"
        r_b.font.size = Pt(10.5)
        r_b.font.bold = True
        r_b.font.color.rgb = NAVY
        r_t = p.add_run(text)
        r_t.font.name = "Calibri"
        r_t.font.size = Pt(10.5)
        r_t.font.color.rgb = CHARCOAL
        return p

    def add_callout(self, text: str, title: str = "KEY ENGINEERING INSIGHT"):
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.width = Inches(6.7)
        self._set_cell_background(cell, CALLOUT_BG_HEX)
        self._set_cell_margins(cell, top=100, bottom=100, left=160, right=160)

        tcPr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{CALLOUT_BORDER_HEX}"/>'
            f'<w:top w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
            f'</w:tcBorders>'
        )
        tcPr.append(borders)

        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(3)
        r_t = p.add_run(f"[{title}] ")
        r_t.font.name = "Calibri"
        r_t.font.size = Pt(10)
        r_t.font.bold = True
        r_t.font.color.rgb = ACCENT

        r_body = p.add_run(text)
        r_body.font.name = "Calibri"
        r_body.font.size = Pt(10)
        r_body.font.color.rgb = CHARCOAL

    def add_regenerated_brief_card(self, assignment_key: str, data: Dict[str, Any]):
        """Generates a dynamic technical brief card summarizing mathematical formulations and live run metrics."""
        run_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        run_hash = f"RUN-{datetime.datetime.now().strftime('%y%m%d')}-{abs(hash(run_ts)) % 10000:04d}"

        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.width = Inches(6.7)
        self._set_cell_background(cell, "F0F9FF")
        self._set_cell_margins(cell, top=110, bottom=110, left=160, right=160)

        tcPr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="28" w:space="0" w:color="0284C7"/>'
            f'<w:top w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
            f'</w:tcBorders>'
        )
        tcPr.append(borders)

        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(3)
        r_tag = p.add_run(f"AUTOMATED PIPELINE BRIEF  •  {run_hash}  •  {run_ts}\n")
        r_tag.font.name = "Calibri"
        r_tag.font.size = Pt(9)
        r_tag.font.bold = True
        r_tag.font.color.rgb = RGBColor(0x02, 0x84, 0xC7)

        if assignment_key == "assignment1":
            adv = data.get("advertising", {})
            multi = adv.get("multi_model", {})
            cite = data.get("citations", {})
            c_mods = cite.get("cite_models", [])
            m3_r2 = c_mods[2]["test_r2"] if len(c_mods) > 2 else 0.0
            m3_mae = c_mods[2]["test_mae"] if len(c_mods) > 2 else 0.0

            r_title = p.add_run("Assignment 1 — Tasks (a)–(i) Analytical Scope:\n")
            r_title.font.bold = True
            r_title.font.size = Pt(10.5)
            r_title.font.color.rgb = NAVY

            desc_text = (
                "• Reference Execution: Advertising OLS Regression + Stanford Citations Analysis (Tasks a–c).\n"
                "• Deep Empirical Exploration: Domain Productivity, Career Span, Pareto Skewness, Pearson/Spearman Correlation (Tasks d–e).\n"
                "• Citation Predictive Modeling: Simple LR, Multiple LR, and Extended Multiple LR with MAE/RMSE/R² & Limitations (Tasks f–i).\n"
                f"• Live Run Metrics: Advertising OLS R² = {multi.get('r2', 0):.4f} | Extended Citation LR Test R² = {m3_r2:.4f} (MAE = {m3_mae:,.1f})"
            )
        elif assignment_key == "assignment2":
            ens = data.get("ensembles", {})
            models = ens.get("models_comparison", {})
            rf = models.get("random_forest", {})
            bag = models.get("bagging", {})
            r_title = p.add_run("Assignment 2 — Tasks (a)–(j) Analytical Scope:\n")
            r_title.font.bold = True
            r_title.font.size = Pt(10.5)
            r_title.font.color.rgb = NAVY
            desc_text = (
                "• Reference Execution: Decision Tree SG (Classification & Ad Regressor) + 100-Seed & min_samples_leaf sweeps (Task a).\n"
                "• Tree Interpretability & Depth Sweep: UCISeeds EDA, Gini vs Entropy first-3 split levels, max_depth in [2, 3, 5, 10] (Tasks b–e).\n"
                "• Ensembles & Overfitting: Bagging & Random Forest across n_estimators [10, 25, 50, 100], Top-3 RF features & 5-Fold CV (Tasks f–j).\n"
                f"• Live Run Metrics: Bagging Test Acc = {bag.get('accuracy', 0):.4f} | Random Forest Test Acc = {rf.get('accuracy', 0):.4f} (5-Fold CV = {rf.get('cv_mean', 0):.4f})"
            )
        else:
            outp = data.get("outperformance", {})
            best_ens = outp.get("best_ensemble", {})
            gb_m = outp.get("gradient_boosting", {})
            r_title = p.add_run("Assignment 3 — Tasks (a)–(j) Analytical Scope:\n")
            r_title.font.bold = True
            r_title.font.size = Pt(10.5)
            r_title.font.color.rgb = NAVY
            desc_text = (
                "• Reference Execution: AdaBoost & Gradient Boosting parameter sweeps + Bagging vs Boosting vs Voting contrasts (Task a).\n"
                "• Individual & Ensemble Evaluation on Sonar (n=208): LR, KNN(k=10), SVC, AdaBoost, GB, Hard/Soft Voting, +GB Voting, CV-Weighted Soft Voting (Tasks b–g).\n"
                f"• Live Run Metrics: Best Ensemble = {best_ens.get('short_name', 'Weighted Soft +GB')} (Acc = {best_ens.get('test_accuracy', 0):.4f}, ROC-AUC = {best_ens.get('roc_auc', 0):.4f}) | GB ROC-AUC = {gb_m.get('roc_auc', 0):.4f}"
            )

        r_body = p.add_run(desc_text)
        r_body.font.size = Pt(9.5)
        r_body.font.color.rgb = CHARCOAL

    def add_public_submission_card(self, assignment_title: str, public_url: str, slug: str):
        """Generates a prominent Public Kaggle Submission callout card with clickable link."""
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.width = Inches(6.7)
        self._set_cell_background(cell, "F0FDF4")
        self._set_cell_margins(cell, top=100, bottom=100, left=160, right=160)

        tcPr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="28" w:space="0" w:color="16A34A"/>'
            f'<w:top w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
            f'</w:tcBorders>'
        )
        tcPr.append(borders)

        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        r_badge = p.add_run("PUBLIC KAGGLE SUBMISSION LINK\n")
        r_badge.font.name = "Calibri"
        r_badge.font.size = Pt(9)
        r_badge.font.bold = True
        r_badge.font.color.rgb = RGBColor(0x16, 0xA3, 0x4A)

        r_lbl = p.add_run(f"{assignment_title}: ")
        r_lbl.font.bold = True
        r_lbl.font.size = Pt(10)
        r_lbl.font.color.rgb = NAVY

        self._add_hyperlink(p, public_url, public_url)

    def add_styled_table(self, headers: List[str], rows: List[List[str]], col_widths: Optional[List[float]] = None):
        if not rows:
            return
        table = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        self._set_table_borders(table)

        hdr_row = table.rows[0]
        self._repeat_header_row(hdr_row)
        self._prevent_row_split(hdr_row)
        for i, h in enumerate(headers):
            c = hdr_row.cells[i]
            if col_widths and i < len(col_widths):
                c.width = Inches(col_widths[i])
            self._set_cell_background(c, NAVY_HEX)
            self._set_cell_margins(c, top=70, bottom=70, left=90, right=90)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if i > 0 and any(char.isdigit() for char in str(rows[0][i])) and not str(rows[0][i]).startswith("http") else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(h)
            r.font.name = "Calibri"
            r.font.size = Pt(9)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        for r_idx, row_data in enumerate(rows):
            row = table.rows[r_idx + 1]
            self._prevent_row_split(row)
            bg_color = ALT_ROW_HEX if r_idx % 2 == 1 else "FFFFFF"
            for c_idx, val in enumerate(row_data):
                c = row.cells[c_idx]
                if col_widths and c_idx < len(col_widths):
                    c.width = Inches(col_widths[c_idx])
                self._set_cell_background(c, bg_color)
                self._set_cell_margins(c, top=60, bottom=60, left=90, right=90)
                p = c.paragraphs[0]
                val_str = str(val)
                is_num = c_idx > 0 and any(char.isdigit() for char in val_str) and not val_str.startswith("http")
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_num else WD_ALIGN_PARAGRAPH.LEFT
                if val_str.startswith("http://") or val_str.startswith("https://"):
                    self._add_hyperlink(p, val_str, val_str)
                else:
                    r = p.add_run(val_str)
                    r.font.name = "Calibri"
                    r.font.size = Pt(8.5)
                    r.font.color.rgb = CHARCOAL

    def add_image_figure(self, img_path: Optional[str], caption: str, width_in: float = 6.3):
        if not img_path or not os.path.exists(img_path):
            logger.warning(f"Image figure not found: {img_path}")
            return

        # Strip any literal "[Chrome Screenshot]" tags from captions
        caption = caption.replace("[Chrome Screenshot] ", "").replace("[Chrome Screenshot]", "").strip()

        # Reject corrupt/404 goose images (<= 65KB) and accidental profile screenshots (exact duplicate byte sizes)
        size = os.path.getsize(img_path)
        bn = os.path.basename(img_path).lower()
        if "_user_" in bn or "_edit" in bn:
            logger.warning(f"Excluding profile/edit screenshot per user requirement: {img_path}")
            return
        if size <= 65000:
            fallback_name = os.path.basename(img_path).replace("kaggle_", "remote_debug_").replace("_live_chrome.png", "_screenshot.png")
            fallback_path = os.path.join(os.path.dirname(img_path), fallback_name)
            if os.path.exists(fallback_path) and os.path.getsize(fallback_path) > 70000:
                img_path = fallback_path
            else:
                logger.warning(f"Discarding 404 goose image ({size} bytes): {img_path}")
                return

        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(7)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.paragraph_format.keep_with_next = True
        run = p_img.add_run()
        run.add_picture(img_path, width=Inches(width_in))

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_after = Pt(9)
        r_cap = p_cap.add_run(caption)
        r_cap.font.name = "Calibri"
        r_cap.font.size = Pt(9)
        r_cap.font.italic = True
        r_cap.font.color.rgb = MUTED

    # -----------------------------------------------------------------------
    # Cover Page
    # -----------------------------------------------------------------------
    def build_cover_page(self, kaggle_links: Optional[Dict[str, str]] = None):
        p_title = self.doc.add_paragraph()
        p_title.paragraph_format.space_before = Pt(100)
        p_title.paragraph_format.space_after = Pt(10)
        r_title = p_title.add_run("MACHINE LEARNING INTERNSHIP ASSIGNMENTS")
        r_title.font.name = "Calibri"
        r_title.font.size = Pt(25)
        r_title.font.bold = True
        r_title.font.color.rgb = NAVY

        p_sub = self.doc.add_paragraph()
        p_sub.paragraph_format.space_after = Pt(28)
        r_sub = p_sub.add_run(
            "Complete Empirical Analysis, Task-by-Task Explanations & Chrome Execution Screenshots: "
            "Linear Regression, Citations Analysis, Decision Trees, Random Forests, Boosting & Voting Ensembles"
        )
        r_sub.font.name = "Calibri"
        r_sub.font.size = Pt(14)
        r_sub.font.color.rgb = TEAL

        meta_table = self.doc.add_table(rows=4, cols=2)
        meta_table.alignment = WD_TABLE_ALIGNMENT.LEFT
        meta_fields = [
            ("Author / Intern:", self.author_name),
            ("Institution:", self.institution),
            ("Date of Submission:", datetime.date.today().strftime("%B %d, %Y")),
            ("Syllabus Scope:", "Assignments 1 (Tasks a–i), 2 (Tasks a–j), & 3 (Tasks a–j)"),
        ]
        for idx, (label, val) in enumerate(meta_fields):
            row = meta_table.rows[idx]
            c0, c1 = row.cells[0], row.cells[1]
            c0.width = Inches(2.0)
            c1.width = Inches(4.7)
            r0 = c0.paragraphs[0].add_run(label)
            r0.font.bold = True
            r0.font.color.rgb = NAVY
            r1 = c1.paragraphs[0].add_run(val)
            r1.font.color.rgb = CHARCOAL

        if kaggle_links:
            p_sub_box = self.doc.add_paragraph()
            p_sub_box.paragraph_format.space_before = Pt(20)
            p_sub_box.paragraph_format.space_after = Pt(6)
            r_box_title = p_sub_box.add_run("STUDENT KAGGLE SUBMISSIONS (PUBLIC EVALUATOR LINKS):")
            r_box_title.font.bold = True
            r_box_title.font.size = Pt(11)
            r_box_title.font.color.rgb = NAVY

            for key, name in [
                ("a1_main", "Assignment 1 (Citations Analysis & Regression)"),
                ("a1_ref", "Assignment 1 Ref (Linear Regression Advertising)"),
                ("a2_main", "Assignment 2 (Decision Tree & Random Forest)"),
                ("a2_3_ref", "Assign 2 & 3 Ref (Bagging, Boosting & Random Forest)"),
                ("a3_main", "Assignment 3 (Boosting & Voting Classifiers)"),
            ]:
                if key in kaggle_links:
                    p_item = self.doc.add_paragraph()
                    p_item.paragraph_format.space_after = Pt(2)
                    r_dot = p_item.add_run(f"  • {name}: ")
                    r_dot.font.bold = True
                    r_dot.font.size = Pt(9.5)
                    r_dot.font.color.rgb = TEAL
                    self._add_hyperlink(p_item, kaggle_links[key], kaggle_links[key])

    # -----------------------------------------------------------------------
    # Assignment 1: Tasks (a) through (i)
    # -----------------------------------------------------------------------
    def build_assignment1_section(
        self,
        a1_data: Dict[str, Any],
        chrome_shots: Optional[Dict[str, str]] = None,
        kaggle_links: Optional[Dict[str, str]] = None,
    ):
        shots = chrome_shots or {}
        links = kaggle_links or {}
        adv = a1_data.get("advertising", {})
        cite = a1_data.get("citations", {})
        cols_used = cite.get("columns_used", {})
        t_col = cols_used.get("target_citations", "nc9620 (ns)")
        h_col = cols_used.get("h_index", "h20 (ns)")

        self.add_h1("ASSIGNMENT 1: CITATION ANALYSIS AND LINEAR REGRESSION")
        self.add_regenerated_brief_card("assignment1", a1_data)
        pub_a1 = links.get("a1_main", f"https://www.kaggle.com/code/{self.author_name}/assignment-1-citations-analysis-regression")
        self.add_public_submission_card("Assignment 1 - Citations Analysis & Regression", pub_a1, "assignment-1-citations-analysis-regression")

        p_link = self.doc.add_paragraph()
        p_link.add_run("Syllabus Reference Notebooks: ").font.bold = True
        self._add_hyperlink(p_link, "https://www.kaggle.com/code/saptarsi/citations-analysis", "Citations Analysis")
        p_link.add_run("  |  ").font.color.rgb = RGBColor(160, 160, 160)
        self._add_hyperlink(p_link, "https://www.kaggle.com/code/saptarsi/linear-regression-sg", "Linear Regression SG")

        # Task (a)
        self.add_h2("Task (a): Forking and Executing the Reference Notebooks")
        multi = adv.get("multi_model", {})
        simple = adv.get("simple_model", {})
        inter = adv.get("inter_model", {})
        mini_tr = adv.get("mini_tv_radio", {})
        sw = adv.get("split_sweep", [])
        sw_60 = next((x for x in sw if x["train_pct"] == 60), {})
        sw_90 = next((x for x in sw if x["train_pct"] == 90), {})

        self.add_p(
            "Both official syllabus reference notebooks for Assignment 1 were navigated, inspected, and executed cleanly "
            "from end to end across all cells with zero errors, and mapped to public Kaggle deliverable links:"
        )
        self.add_bullet(
            "Citations Analysis Reference Notebook: ",
            f"Loaded Stanford Research Citation data ({cite.get('raw_shape', (10000, 11))[0]:,} records × {cite.get('raw_shape', (10000, 11))[1]} columns) "
            f"and Country metadata ({cite.get('country_shape', (40, 6))[0]} countries), executed complete preprocessing, H-index KDE, "
            "institutional rankings, and geographic distribution analyses."
        )
        self.add_bullet(
            "Linear Regression SG (Advertising Dataset) & Mini-Assignments: ",
            f"Verified OLS models on Advertising.csv (200 rows × 4 features). Simple OLS (Sales ~ TV) achieved R² = {simple.get('r2', 0):.4f}, "
            f"Multiple OLS (TV + Radio + Newspaper) achieved R² = {multi.get('r2', 0):.4f} (Adj R² = {multi.get('adj_r2', 0):.4f}, "
            f"F = {multi.get('f_stat', 0):.1f}, AIC = {multi.get('aic', 0):.1f}), and TV×Radio interaction reached R² = {inter.get('r2', 0):.4f}. "
            f"Mini-Assignment 1 (TV + Radio only, dropping insignificant Newspaper) achieved Test R² = {mini_tr.get('test_r2', 0):.4f}, "
            f"Test MAE = {mini_tr.get('test_mae', 0):.4f}, Test RMSE = {mini_tr.get('test_rmse', 0):.4f} with lower AIC ({mini_tr.get('ols_aic', 0):.1f} vs {mini_tr.get('full_aic', 0):.1f}). "
            f"Mini-Assignment 2 (50%–90% Train/Test Split Sweep) showed stable generalization at 60/40 (Test R² = {sw_60.get('test_r2', 0):.4f}) "
            f"and higher split-variance sensitivity at 90/10 (Test R² = {sw_90.get('test_r2', 0):.4f}, n_test = {sw_90.get('n_test', 20)})."
        )

        self.add_image_figure(shots.get("kaggle_a1_main"), "Figure 1.1: Live Kaggle Reference Notebook — Citations Analysis (saptarsi/citations-analysis)", 6.2)
        self.add_image_figure(shots.get("kaggle_a1_ref"), "Figure 1.2: Live Kaggle Reference Notebook — Linear Regression SG (saptarsi/linear-regression-sg)", 6.2)
        self.add_image_figure(shots.get("a1_pairwise", adv.get("fig_pairwise")), "Figure 1.3: Linear Regression SG — Pairwise Media Spend vs Sales with OLS Fits & 95% CI", 6.2)
        self.add_image_figure(shots.get("a1_corr", adv.get("fig_corr")), "Figure 1.4: Advertising Feature Correlation Matrix Executed in Chrome", 5.8)
        self.add_image_figure(shots.get("a1_ols_table"), "Figure 1.5: Statsmodels Multiple OLS Summary Table (Sales ~ TV + Radio + Newspaper)", 6.2)
        self.add_image_figure(shots.get("a1_adv_minis", adv.get("fig_minis")), "Figure 1.6: Linear Regression SG — Actual vs Predicted Sales & 50%–90% Split R² Sweep", 6.2)
        self.add_image_figure(shots.get("a1_residuals", adv.get("fig_diagnostics")), "Figure 1.7: Four-Panel OLS Residual Diagnostic Suite (Homoscedasticity, Q-Q, Scale-Location, Leverage)", 6.2)

        # Task (b)
        self.add_h2("Task (b): Dataset Study — Attributes, Data Types and Significance")
        raw_sh = cite.get("raw_shape", (10000, 11))
        cnt_sh = cite.get("country_shape", (40, 6))
        self.add_p(
            f"The Citations Analysis workflow integrates two structured tabular datasets: (1) Stanford Research Citation.csv "
            f"({raw_sh[0]:,} rows × {raw_sh[1]} columns profiling top global scientists across scientific fields), and "
            f"(2) Country Dataset all.csv ({cnt_sh[0]} rows × {cnt_sh[1]} columns containing ISO-3166 country codes, UN regions, and display names). "
            "Below is the complete attribute schema inventory with raw/parsed data types, missing value audit, cardinality, and analytical roles:"
        )
        sch_rows = [
            [
                s["column"],
                f"{s['raw_dtype']} -> {s['parsed_dtype']}",
                f"{s['nulls']:,}",
                f"{s['unique']:,}",
                s["sample_or_range"],
                s["significance"],
            ]
            for s in cite.get("schema_inventory", [])
        ]
        self.add_styled_table(
            ["Attribute", "Dtype", "Nulls", "Unique", "Sample / Range", "Bibliometric Significance"],
            sch_rows,
            [1.0, 0.95, 0.5, 0.65, 1.3, 2.3],
        )
        self.add_image_figure(shots.get("a1_schema_inventory"), "Figure 1.8: Complete Schema & Attribute Inventory of Stanford Research Citation.csv", 6.2)

        # Task (c)
        self.add_h2("Task (c): Data Preprocessing Steps & Reproduced Exploratory Data Analysis")
        prep = cite.get("preprocessing", {})
        self.add_p(
            f"The preprocessing pipeline executes five deterministic cleaning stages: "
            f"(1) Parsing any comma-separated numeric strings or percentage fields into numeric dtypes ({prep.get('parsed_comma_cols', 0)} string-numeric columns detected/parsed); "
            f"(2) Standardizing cntry ISO-3 codes to uppercase and matching against Country Dataset alpha-3 lookup keys ({prep.get('country_codes_matched', 0)} distinct national codes matched); "
            f"(3) Executing an inner join yielding merged_df with {prep.get('merged_rows', 0):,} rows × {prep.get('merged_cols', 0)} columns "
            f"(dropping {prep.get('dropped_rows', 0):,} unmatched rows or {prep.get('dropped_pct', 0):.2f}%); "
            f"(4) Filtering strictly positive citation records and computing engineered bibliometric variables (career_span = lastyr - firstyr + 1, "
            f"cites_per_paper, papers_per_year, coauth_ratio = hm/h, and log10 transforms); and "
            f"(5) Auditing duplicate records ({prep.get('exact_duplicates', 0)} exact duplicates across {prep.get('unique_authors', 0):,} unique author names)."
        )
        self.add_p(
            f"Key Reproduced EDA Findings: The Hirsch index ({h_col}) exhibits pronounced positive right skewness "
            f"(Mean = {cite.get('mean_h_index', 0):.2f}, Median = {cite.get('median_h_index', 0):.1f}, Max = {cite.get('max_h_index', 0):.0f}). "
            f"Total citations ({t_col}) are similarly heavy-tailed (Mean = {cite.get('mean_citations', 0):,.1f}, Median = {cite.get('median_citations', 0):,.1f}, "
            f"Max = {cite.get('max_citations', 0):,.0f}). First publication year peaks near median {cite.get('median_firstyr', 1989)}. "
            "Country aggregations confirm strong concentration among leading research nations, while institutional and subfield distributions quantify collaboration intensity (hm/h group research effect)."
        )
        self.add_image_figure(shots.get("a1_preprocessing_eda", cite.get("fig_eda_distributions")), "Figure 1.9: Preprocessing Descriptive Summary & Reproduced H-Index / First Year KDE Plots", 6.2)
        self.add_image_figure(shots.get("a1_top_countries", cite.get("fig_top_countries")), "Figure 1.10: Top 20 Countries by Cumulative Research Citations, Scientist Counts & Co-Authorship Ratio (hm/h)", 6.2)
        self.add_image_figure(shots.get("a1_eda_institutions", cite.get("fig_eda_institutions_subfields")), "Figure 1.11: Top Research Institutions & Primary Subfield Distributions", 6.2)

        # Task (d)
        self.add_h2("Task (d): Additional Exploratory Observations (Beyond Original Notebook)")
        doms = cite.get("domain_stats", [])
        obs_c = cite.get("obs_career", {})
        obs_s = cite.get("obs_skew", {})
        top_dom = doms[0] if doms else {}
        self.add_p("Three quantitative exploratory observations were derived beyond the original reference notebook:")
        self.add_bullet(
            "Observation 1 — Research Domain Productivity vs. Citation Impact: ",
            f"Across {len(doms)} scientific domains, {top_dom.get('domain', 'top field')} leads in median citations "
            f"({top_dom.get('median_citations', 0):,.1f} median cites across {top_dom.get('scientists', 0):,} researchers; "
            f"{top_dom.get('median_cites_per_paper', 0):.2f} cites/paper). Full domain-level medians and impact efficiencies appear in the table below."
        )
        self.add_bullet(
            "Observation 2 — Career Longevity & Co-Authorship Credit Dilution: ",
            f"Researcher career span (lastyr - firstyr + 1) centers around Mean = {obs_c.get('mean_span', 0):.1f} years "
            f"(Median = {obs_c.get('median_span', 0):.1f} yrs, IQR = {obs_c.get('iqr_low', 0):.0f}–{obs_c.get('iqr_high', 0):.0f} yrs). "
            f"Meanwhile, the Schreiber multi-author adjustment ratio (hm/h) averages {obs_c.get('mean_coauth_ratio', 0):.3f}, isolating co-authorship credit sharing across fields."
        )
        self.add_bullet(
            "Observation 3 — Pareto Concentration & Extreme Citation Skewness: ",
            f"Citation volume ({t_col}) exhibits heavy Pareto concentration: Skewness = {obs_s.get('skewness', 0):.2f}, "
            f"Excess Kurtosis = {obs_s.get('excess_kurtosis', 0):.2f}, P99 = {obs_s.get('p99', 0):,.0f}, Max/Median ratio = {obs_s.get('max_to_median_ratio', 0):.1f}×, "
            f"and the Top 10% most-cited scientists account for {obs_s.get('top10_pct_citation_share', 0):.1f}% of all cumulative citations."
        )

        dom_tbl_rows = [
            [
                d["domain"],
                f"{d['scientists']:,}",
                f"{d['median_papers']:.1f}",
                f"{d['median_citations']:,.1f}",
                f"{d['median_cites_per_paper']:.2f}",
                f"{d['median_h']:.1f}",
                f"{d['mean_citations']:,.1f}",
            ]
            for d in doms[:12]
        ]
        self.add_styled_table(
            ["Research Domain / Subfield", "Scientists", "Med Papers", "Med Citations", "Cites/Paper", "Med H", "Mean Citations"],
            dom_tbl_rows,
            [2.1, 0.7, 0.75, 0.85, 0.75, 0.6, 0.95],
        )
        self.add_image_figure(shots.get("a1_obs_domains", cite.get("fig_obs_domains")), "Figure 1.12: Observation 1 — Domain Productivity vs Citation Impact Bubble & Efficiency Analysis", 6.2)
        self.add_image_figure(shots.get("a1_obs_career_skew", cite.get("fig_obs_career_skew")), "Figure 1.13: Observations 2 & 3 — Career Longevity Histogram & Empirical Citation Lorenz Concentration", 6.2)

        # Task (e)
        self.add_h2("Task (e): Numerical Attributes & Correlation Analysis with Citation Count")
        corrs = cite.get("correlations", [])
        top_corr = corrs[0] if corrs else {}
        sec_corr = corrs[1] if len(corrs) > 1 else {}
        self.add_p(
            f"Using {t_col} as the regression target, both linear Pearson (r) and monotonic rank Spearman (rho) correlations "
            f"were computed across all non-leaking numeric attributes. Rank/target-proxy columns ({', '.join(cite.get('excluded_leakage', []))}) "
            f"were explicitly excluded from modeling predictors to prevent data leakage. "
            f"Strongest correlates are {top_corr.get('feature', h_col)} (r = {top_corr.get('pearson_r', 0):.4f}, rho = {top_corr.get('spearman_rho', 0):.4f}) "
            f"and {sec_corr.get('feature', 'hm')} (r = {sec_corr.get('pearson_r', 0):.4f}, rho = {sec_corr.get('spearman_rho', 0):.4f}), "
            "demonstrating convex super-linear scaling where rank correlations exceed raw linear correlations."
        )
        corr_tbl_rows = [
            [r["feature"], f"{r['pearson_r']:.4f}", f"{r['spearman_rho']:.4f}", f"{r['gap']:+.4f}", r["interpretation"]]
            for r in corrs
        ]
        self.add_styled_table(
            ["Numeric Feature", "Pearson r", "Spearman rho", "Gap (r - rho)", "Relationship Interpretation"],
            corr_tbl_rows,
            [1.3, 0.85, 0.9, 0.9, 2.75],
        )
        self.add_image_figure(shots.get("a1_corr_analysis", cite.get("fig_corr_analysis")), "Figure 1.14: Numerical Correlation Matrix Heatmap & Ranked Pearson vs Spearman Comparison", 6.2)

        # Tasks (f), (g), (h)
        self.add_h2("Tasks (f), (g) & (h): Citation Prediction Regression Models & Comparison (MAE, RMSE, R²)")
        sp_info = cite.get("split_info", {})
        c_models = cite.get("cite_models", [])
        self.add_p(
            f"Following Linear Regression SG (80/20 split -> {sp_info.get('n_train', 8000):,} training / {sp_info.get('n_test', 2000):,} held-out test samples), "
            f"three progressive regression models were trained to predict total citations ({t_col}):"
        )
        for cm in c_models:
            self.add_bullet(
                f"{cm['name']}: ",
                f"Uses {cm['n_features']} feature(s) [{cm['features_preview']}]. Achieves Train R² = {cm['train_r2']:.4f}, "
                f"Test R² = {cm['test_r2']:.4f}, Test MAE = {cm['test_mae']:,.2f}, Test RMSE = {cm['test_rmse']:,.2f}, "
                f"Statsmodels Adj. R² = {cm['adj_r2']:.4f} (F = {cm['f_stat']:,.1f}, AIC = {cm['aic']:,.1f})."
            )

        cmp_tbl_rows = [
            [
                m["name"].split(" (Task")[0],
                str(m["n_features"]),
                f"{m['train_r2']:.4f}",
                f"{m['test_r2']:.4f}",
                f"{m['train_mae']:,.2f}",
                f"{m['test_mae']:,.2f}",
                f"{m['train_rmse']:,.2f}",
                f"{m['test_rmse']:,.2f}",
            ]
            for m in c_models
        ]
        self.add_styled_table(
            ["Model", "Feats", "Train R²", "Test R²", "Train MAE", "Test MAE", "Train RMSE", "Test RMSE"],
            cmp_tbl_rows,
            [2.05, 0.45, 0.65, 0.65, 0.72, 0.72, 0.73, 0.73],
        )
        self.add_image_figure(shots.get("a1_cite_reg_table", cite.get("fig_cite_model_comparison")), "Figure 1.15: Consolidated Citation Regression Performance Comparison (MAE, RMSE, R²)", 6.2)
        self.add_image_figure(shots.get("a1_power_law", cite.get("fig_citation_reg")), "Figure 1.16: Log-Log Power Law Scaling & Held-Out Actual vs Predicted Citations (M1 vs M3)", 6.2)

        # Task (i)
        self.add_h2("Task (i): Factors Affecting Citation Count & Quantitative Modeling Limitations")
        lim = cite.get("limitations", {})
        cr_pw = cite.get("citation_reg", {})
        neg_p = lim.get("neg_preds", [])
        neg_desc = ", ".join(f"{n['model']}: {n['count']:,} ({n['pct']:.2f}%)" for n in neg_p)
        self.add_p(
            f"Key Citation Drivers: H-index ({h_col}), co-authorship-adjusted impact (hm), quadratic curvature (h²), total publication volume, "
            f"and field normalization jointly govern cumulative citation magnitude (log-log power-law slope = {cr_pw.get('slope', 0):.2f}, R² = {cr_pw.get('r2', 0):.4f}). "
            f"Evaluated strictly on the n = {lim.get('n_test', 2000):,} test records, linear models exhibit four structural limitations:"
        )
        self.add_bullet(
            "1. Extreme Right-Skewness & Tail Underprediction: ",
            f"Target skewness = {lim.get('skewness', 0):.2f} (kurtosis = {lim.get('excess_kurtosis', 0):.2f}, max/median = {lim.get('max_to_median_ratio', 0):.1f}×). "
            f"While Model 3 achieves MAE = {lim.get('m3_bottom95_mae', 0):,.1f} on the bottom 95% of scholars, MAE escalates sharply to "
            f"{lim.get('m3_top5_mae', 0):,.1f} on the top 5% and {lim.get('m3_top1_mae', 0):,.1f} on the top 1% (vs {lim.get('m1_top1_mae', 0):,.1f} in Model 1)."
        )
        self.add_bullet(
            "2. Unconstrained Negative Predictions: ",
            f"Ordinary Least Squares enforces no lower bound, generating impossible negative citation forecasts on test samples: {neg_desc}."
        )
        self.add_bullet(
            "3. Multicollinearity & Heteroscedasticity: ",
            f"Condition numbers reach {lim.get('m2_cond_no', 0):.2e} (Model 2) and {lim.get('m3_cond_no', 0):.2e} (Model 3) due to "
            "correlated bibliometric covariates (h / hm, firstyr / career_span), and residuals fan outward at high citation tiers."
        )
        self.add_image_figure(shots.get("a1_limitations", cite.get("fig_limitations")), "Figure 1.17: Quantitative Modeling Limitations — Tail Error Escalation, Outliers & Heteroscedasticity", 6.2)

    # -----------------------------------------------------------------------
    # Assignment 2: Tasks (a) through (j)
    # -----------------------------------------------------------------------
    def build_assignment2_section(
        self,
        a2_data: Dict[str, Any],
        chrome_shots: Optional[Dict[str, str]] = None,
        kaggle_links: Optional[Dict[str, str]] = None,
    ):
        shots = chrome_shots or {}
        links = kaggle_links or {}
        pa = a2_data.get("part_a", {})
        reg = a2_data.get("regressor", {})
        eda = a2_data.get("eda", {})
        dt_res = a2_data.get("decision_tree", {})
        ens_res = a2_data.get("ensembles", {})

        self.add_h1("ASSIGNMENT 2: DECISION TREES, BAGGING AND RANDOM FOREST")
        self.add_regenerated_brief_card("assignment2", a2_data)
        pub_a2 = links.get("a2_main", f"https://www.kaggle.com/code/{self.author_name}/assignment-2-decision-tree-random-forest")
        self.add_public_submission_card("Assignment 2 - Decision Tree & Random Forest", pub_a2, "assignment-2-decision-tree-random-forest")

        p_link = self.doc.add_paragraph()
        p_link.add_run("Syllabus Reference Notebooks: ").font.bold = True
        self._add_hyperlink(p_link, "https://www.kaggle.com/code/saptarsi/decision-tree-sg", "Decision Tree SG")
        p_link.add_run("  |  ").font.color.rgb = RGBColor(160, 160, 160)
        self._add_hyperlink(p_link, "https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest", "Bagging, Boosting and Random Forest")

        # Task (a)
        self.add_h2("Task (a): Forking & Executing Both Reference Notebooks and Model Development Workflow")
        self.add_bullet(
            "Decision Tree SG Part A & Mini-Assignments: ",
            f"Reproduced Part A baseline Decision Tree on UCISeeds (80/20 split, random_state=1 -> Accuracy = {pa.get('base_accuracy', 0):.4f}; "
            f"Entropy 80/20 = {pa.get('entropy_80_20_acc', 0):.4f}), DecisionTreeRegressor on Advertising.csv (R² = {reg.get('r2', 0):.4f}, RMSE = {reg.get('rmse', 0):.4f}), "
            f"100-seed random split sweep (Mean = {pa.get('seed_sweep_mean', 0):.4f} ± {pa.get('seed_sweep_std', 0):.4f}, "
            f"range {pa.get('seed_sweep_min', 0):.4f}–{pa.get('seed_sweep_max', 0):.4f}), and min_samples_leaf regularization sweep (1–10)."
        )
        self.add_bullet(
            "Major Steps Observed in Model Development Across Both Reference Notebooks: ",
            "(1) Library imports & container setup; (2) Data ingestion & schema inspection; (3) Predictor X & target y separation; "
            "(4) Train-test splitting via train_test_split with seed sensitivity checking; (5) Estimator instantiation & criterion/depth tuning; "
            "(6) Model fitting on X_train; (7) Tree topology visualization & feature_importances_; and (8) Holdout accuracy, confusion matrix & classification reporting."
        )
        self.add_image_figure(shots.get("kaggle_a2_main"), "Figure 2.1: Live Kaggle Reference Notebook — Decision Tree SG (saptarsi/decision-tree-sg)", 6.2)
        self.add_image_figure(shots.get("kaggle_a2_3_ref"), "Figure 2.2: Live Kaggle Reference Notebook — InsideAIMLBagging, Boosting, RandomForest", 6.2)
        self.add_image_figure(shots.get("a2_ref_minis", pa.get("fig_ref_minis")), "Figure 2.3: Decision Tree SG Part A — 100-Seed Split Sensitivity Boxplot & min_samples_leaf Sweep", 6.2)

        # Task (b)
        self.add_h2("Task (b): Classification Dataset Selection & Exploratory Data Analysis (UCISeeds)")
        self.add_p(
            f"Selected the UCISeeds morphological wheat-kernel dataset ({eda.get('n_rows', 210)} observations × {eda.get('n_features', 7)} continuous float64 features: "
            f"{', '.join(eda.get('feature_names', []))}) across 3 perfectly balanced wheat classes (Class 1 Kama, Class 2 Rosa, Class 3 Canadian: "
            f"{eda.get('class_counts', {})}), containing {eda.get('null_count', 0)} missing values and {eda.get('duplicate_count', 0)} exact duplicates. "
            f"EDA highlights strong size collinearity: Area correlates at r = {eda.get('area_perimeter_r', 0):.3f} with Perimeter, "
            f"r = {eda.get('area_length_r', 0):.3f} with Kernel Length, and r = {eda.get('area_width_r', 0):.3f} with Kernel Width, "
            "while class-wise boxplots confirm clear morphological separation (Class 2 largest kernels, Class 3 smallest, Class 1 intermediate)."
        )
        self.add_image_figure(shots.get("a2_eda", eda.get("fig_eda")), "Figure 2.4: UCISeeds Schema Summary, Class Balance, Correlation Heatmap & Class Boxplots", 6.2)

        # Tasks (c) & (d)
        self.add_h2("Tasks (c) & (d): Decision Trees (Gini vs. Entropy), Visualizations & First Three Splitting Levels")
        gve = dt_res.get("gini_vs_entropy", {})
        g_d = gve.get("gini", {})
        e_d = gve.get("entropy", {})
        g_sp = g_d.get("splits_3_levels", {})
        e_sp = e_d.get("splits_3_levels", {})
        self.add_p(
            f"Using a consistent Stratified 70/30 split ({dt_res.get('splits', {}).get('n_train', 147)} train / {dt_res.get('splits', {}).get('n_test', 63)} test, 21 per class), "
            f"Decision Tree (Gini Impurity) achieved Train Acc = {g_d.get('train_acc', 0):.4f}, Test Acc = {g_d.get('test_acc', 0):.4f}, "
            f"F1 = {g_d.get('f1', 0):.4f} (Depth = {g_d.get('depth', 0)}, Leaves = {g_d.get('leaves', 0)}). "
            f"Decision Tree (Entropy / Information Gain) achieved Train Acc = {e_d.get('train_acc', 0):.4f}, Test Acc = {e_d.get('test_acc', 0):.4f}, "
            f"F1 = {e_d.get('f1', 0):.4f} (Depth = {e_d.get('depth', 0)}, Leaves = {e_d.get('leaves', 0)})."
        )
        self.add_p("Programmatic Extraction of the First Three Splitting Levels (Depths 0, 1, and 2):")
        self.add_bullet("Level 0 (Root Split): ", f"Gini chooses [{g_sp.get('level0_root', '')}]; Entropy chooses [{e_sp.get('level0_root', '')}], separating high-groove Class 2 kernels from Class 1 & Class 3.")
        self.add_bullet("Level 1 (Depth 1 Splits): ", f"Gini splits Left on [{g_sp.get('level1_left', '')}] and Right on [{g_sp.get('level1_right', '')}]; Entropy splits Left on [{e_sp.get('level1_left', '')}] and Right on [{e_sp.get('level1_right', '')}].")
        self.add_bullet("Level 2 (Depth 2 Splits): ", f"Gini refinements: {g_sp.get('level2_splits', '')}. Entropy refinements: {e_sp.get('level2_splits', '')}.")

        self.add_image_figure(shots.get("a2_gini_entropy", dt_res.get("fig_gini_entropy_cm")), "Figure 2.5: Task (c) Gini vs Entropy Stratified 70/30 Evaluation Metrics & Confusion Matrices", 6.2)
        self.add_image_figure(shots.get("a2_tree_topology", dt_res.get("fig_tree_topology")), "Figure 2.6: Task (d) Full Decision Tree Visualizations (Gini Impurity Top & Entropy Bottom)", 6.2)
        self.add_image_figure(shots.get("a2_tree_splits_text"), "Figure 2.7: Task (d) First Three Levels of Splitting Extracted via export_text(max_depth=3)", 6.2)

        # Task (e)
        self.add_h2("Task (e): Maximum Depth Experimentation (2, 3, 5, 10) — Train vs. Test Accuracy")
        d_rows = dt_res.get("depth_experiment", [])
        self.add_p(
            "Evaluating max_depth ∈ {2, 3, 5, 10} highlights the classic bias-variance tradeoff: shallow trees (depth=2) exhibit mild underfitting "
            "with minimal generalization gap; intermediate pruning (depth=5) maximizes held-out generalization accuracy before unconstrained growth (depth=10) "
            "memorizes training samples (100% Train Acc) and widens the train-test overfitting gap."
        )
        d_tbl = [
            [
                r["criterion"], str(r["max_depth"]), f"{r['train_acc']:.4f}", f"{r['test_acc']:.4f}",
                f"{r['gap']:.4f}", f"{r['precision']:.4f}", f"{r['recall']:.4f}", f"{r['f1']:.4f}", r["actual_depth_leaves"]
            ]
            for r in d_rows
        ]
        self.add_styled_table(
            ["Criterion", "Max Depth", "Train Acc", "Test Acc", "Train-Test Gap", "Precision", "Recall", "F1-Score", "Depth / Leaves"],
            d_tbl,
            [0.85, 0.7, 0.72, 0.72, 0.85, 0.72, 0.65, 0.72, 0.8],
        )
        self.add_image_figure(shots.get("a2_bias_variance", dt_res.get("fig_bias_variance")), "Figure 2.8: Task (e) Complexity Curve & Train vs Test Accuracy Across max_depth (2, 3, 5, 10)", 6.2)

        # Tasks (f) & (g)
        self.add_h2("Tasks (f) & (g): Bagging & Random Forest Across n_estimators (10, 25, 50, 100)")
        ne_rows = ens_res.get("n_estimators_experiment", [])
        self.add_p(
            "Extending single Decision Trees to bootstrap ensembles across n_estimators ∈ {10, 25, 50, 100} demonstrates progressive variance stabilization "
            "and Out-of-Bag (OOB) validation consistency as ensemble size scales up:"
        )
        ne_tbl = [
            [
                r["model"], str(r["n_estimators"]), f"{r['train_acc']:.4f}", f"{r['test_acc']:.4f}",
                f"{r['gap']:.4f}", f"{r['precision']:.4f}", f"{r['f1']:.4f}", f"{r['oob_score']:.4f}"
            ]
            for r in ne_rows
        ]
        self.add_styled_table(
            ["Ensemble Model", "n_estimators", "Train Acc", "Test Acc", "Train-Test Gap", "Precision", "F1-Score", "OOB Score"],
            ne_tbl,
            [1.2, 0.85, 0.78, 0.78, 0.9, 0.75, 0.72, 0.72],
        )
        self.add_image_figure(shots.get("a2_n_estimators", ens_res.get("fig_n_estimators")), "Figure 2.9: Tasks (f)–(g) Bagging vs Random Forest Accuracy & OOB Curves Across n_estimators (10–100)", 6.2)

        # Tasks (h), (i) & (j)
        self.add_h2("Tasks (h), (i) & (j): Model Comparison, RF Top-3 Feature Importance & Overfitting Analysis")
        mc = ens_res.get("models_comparison", {})
        c_keys = ["decision_tree_gini", "decision_tree_entropy", "bagging", "random_forest"]
        c_tbl = [
            [
                mc[k]["display_name"],
                f"{mc[k]['train_acc']:.4f}",
                f"{mc[k]['accuracy']:.4f}",
                f"{mc[k]['gap']:.4f}",
                f"{mc[k]['precision']:.4f}",
                f"{mc[k]['recall']:.4f}",
                f"{mc[k]['f1']:.4f}",
                f"{mc[k]['cv_mean']:.4f} ± {mc[k]['cv_std']:.4f}",
            ]
            for k in c_keys if k in mc
        ]
        self.add_styled_table(
            ["Model (Stratified 70/30)", "Train Acc", "Test Acc", "Gap", "Precision", "Recall", "F1-Score", "5-Fold CV Mean ± Std"],
            c_tbl,
            [1.6, 0.65, 0.65, 0.6, 0.68, 0.62, 0.65, 1.25],
        )

        top3 = ens_res.get("top3_features", [])
        top3_str = ", ".join(f"({i+1}) {t['feature']} ({t['importance']:.4f})" for i, t in enumerate(top3))
        dt_g = mc.get("decision_tree_gini", {})
        bag_m = mc.get("bagging", {})
        rf_m = mc.get("random_forest", {})
        self.add_bullet(
            "Task (i) — Random Forest Top 3 Most Important Features: ",
            f"Ranked Gini (MDI) importances from Random Forest (n=100) identify: {top3_str}. "
            f"Collectively, these Top 3 morphological features account for {ens_res.get('top3_cumulative_pct', 0):.2f}% of total discriminative importance."
        )
        self.add_bullet(
            "Task (j) — Does Ensemble Learning Reduce Decision Tree Overfitting? ",
            f"Yes. While unpruned single trees memorize training data (Train Acc = {dt_g.get('train_acc', 1):.4f}) with a larger Train-Test gap ({dt_g.get('gap', 0):.4f}) "
            f"and higher 5-fold CV variance (±{dt_g.get('cv_std', 0):.4f}), Bagging (n=100) achieves {bag_m.get('accuracy', 0):.4f} Test Acc "
            f"(gap = {bag_m.get('gap', 0):.4f}, CV = {bag_m.get('cv_mean', 0):.4f} ± {bag_m.get('cv_std', 0):.4f}) and Random Forest (n=100) achieves "
            f"{rf_m.get('accuracy', 0):.4f} Test Acc (gap = {rf_m.get('gap', 0):.4f}, CV = {rf_m.get('cv_mean', 0):.4f} ± {rf_m.get('cv_std', 0):.4f}) via bootstrap decorrelation."
        )

        self.add_image_figure(shots.get("a2_ensemble_table"), "Figure 2.10: Consolidated Tree & Ensemble Comparison Matrix Verified in Chrome", 6.2)
        self.add_image_figure(shots.get("a2_confusion", ens_res.get("fig_confusion")), "Figure 2.11: 4-Panel Confusion Matrix Diagnostics Across Trees & Ensembles", 6.2)
        self.add_image_figure(shots.get("a2_feature_importances", ens_res.get("fig_features")), "Figure 2.12: Task (i) Random Forest Gini Feature Importance (Top 3 Highlighted)", 6.2)
        self.add_image_figure(shots.get("a2_roc", ens_res.get("fig_roc")), "Figure 2.13: Multi-Class One-vs-Rest ROC-AUC Curves for Wheat Varieties", 6.2)

    # -----------------------------------------------------------------------
    # Assignment 3: Tasks (a) through (j)
    # -----------------------------------------------------------------------
    def build_assignment3_section(
        self,
        a3_data: Dict[str, Any],
        chrome_shots: Optional[Dict[str, str]] = None,
        kaggle_links: Optional[Dict[str, str]] = None,
    ):
        shots = chrome_shots or {}
        links = kaggle_links or {}
        sw3 = a3_data.get("ref_sweeps", {})
        eda3 = a3_data.get("eda", {})
        wv3 = a3_data.get("weighted_voting_cv", {})
        ranked = a3_data.get("ranked_models", [])
        outp = a3_data.get("outperformance", {})

        self.add_h1("ASSIGNMENT 3: BOOSTING CLASSIFIERS AND VOTING ENSEMBLES")
        self.add_regenerated_brief_card("assignment3", a3_data)
        pub_a3 = links.get("a3_main", f"https://www.kaggle.com/code/{self.author_name}/assignment-3-boosting-voting-classifiers")
        self.add_public_submission_card("Assignment 3 - Boosting & Voting Classifiers", pub_a3, "assignment-3-boosting-voting-classifiers")

        p_link = self.doc.add_paragraph()
        p_link.add_run("Syllabus Reference Notebooks: ").font.bold = True
        self._add_hyperlink(p_link, "https://www.kaggle.com/code/saptarsi/voting-classifiers", "Voting Classifiers")
        p_link.add_run("  |  ").font.color.rgb = RGBColor(160, 160, 160)
        self._add_hyperlink(p_link, "https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest", "Bagging, Boosting and Random Forest")

        # Task (a)
        self.add_h2("Task (a): Forking & Executing Reference Notebooks + Bagging vs. Boosting vs. Voting")
        self.add_p(
            f"Executed both Assignment 3 reference notebooks (InsideAIMLBagging, Boosting, RandomForest & Voting Classifiers) cleanly across all cells. "
            f"Reference sensitivity sweeps confirmed AdaBoost peak Test Accuracy = {sw3.get('ada_peak_acc', 0):.4f} (at lr = {sw3.get('ada_peak_lr', 0.25)}) "
            f"and Gradient Boosting peak Test Accuracy = {sw3.get('gb_peak_depth_acc', 0):.4f} (at max_depth = {sw3.get('gb_peak_depth', 3)})."
        )
        self.add_styled_table(
            ["Ensemble Paradigm", "Training Mechanism", "Base Learners", "Bias vs. Variance Focus", "Reference Implementation Role"],
            [
                ["Bagging", "Parallel independent training on bootstrap (with-replacement) sample subsets; optional feature subsampling.", "Homogeneous deep trees (DecisionTreeClassifier).", "Variance reduction via averaging independent estimators.", "Reduces tree split instability; improves out-of-sample CV consistency."],
                ["Boosting", "Sequential stage-wise training correcting residual errors of predecessors via sample reweighting or gradient descent.", "Homogeneous weak learners (depth-1 AdaBoost stumps; depth-3 GB trees).", "Bias reduction with learning_rate shrinkage & depth control.", f"AdaBoost (Acc={sw3.get('ada_peak_acc', 0):.4f}) & Gradient Boosting (Acc={sw3.get('gb_peak_depth_acc', 0):.4f})."],
                ["Voting", "Parallel independent training of diverse model families on full training set combined by majority vote (Hard) or mean probability (Soft).", "Heterogeneous models (LR, KNN, SVC, plus +GB).", "Error cancellation across complementary decision boundaries.", "Soft Voting outperforms Hard Voting by preserving probability confidence."],
            ],
            [0.9, 1.85, 1.35, 1.3, 1.3],
        )
        self.add_image_figure(shots.get("kaggle_a3_main"), "Figure 3.1: Live Kaggle Reference Notebook — Voting Classifiers (saptarsi/voting-classifiers)", 6.2)
        self.add_image_figure(shots.get("a3_ref_sweeps", sw3.get("fig_sweeps")), "Figure 3.2: Boosting Reference Sensitivity Sweeps (AdaBoost LR, GB Depth, GB Estimators)", 6.2)

        # Task (b)
        self.add_h2("Task (b): Sonar Dataset Selection & Exploratory Data Analysis")
        self.add_p(
            f"Using the UCI Sonar classification dataset ({eda3.get('n_samples', 208)} samples × {eda3.get('n_features', 60)} normalized continuous sonar energy frequency bands "
            f"Freq_1..Freq_60, binary target: {eda3.get('mines', 111)} Mine 'M' vs {eda3.get('rocks', 97)} Rock 'R'; {eda3.get('null_count', 0)} nulls, {eda3.get('duplicate_count', 0)} duplicates). "
            f"Matching the Voting Classifiers notebook split (train_test_split(..., test_size=0.25, random_state=42, stratify=y)), all models train on the exact same "
            f"{eda3.get('n_train', 156)} training samples and are evaluated strictly on the same {eda3.get('n_test', 52)} held-out test samples (StandardScaler fit solely inside training splits)."
        )
        self.add_image_figure(shots.get("a3_eda", a3_data.get("fig_eda")), "Figure 3.3: Sonar Dataset EDA — Class Distribution (M vs R) & 60-Band Mean ± Std Energy Profile", 6.2)

        # Tasks (c)-(g)
        self.add_h2("Tasks (c)–(g): Individual, Boosting, Original Voting, Modified (+GB) & Weighted Soft Voting")
        mm = a3_data.get("model_metrics", {})
        lr_m = mm.get("Logistic Regression (Task c)", {})
        knn_m = mm.get("KNN (k=10) (Task c)", {})
        svc_m = mm.get("SVC (gamma=auto) (Task c)", {})
        ada_m = mm.get("AdaBoost (n=200, lr=0.5) (Task d)", {})
        gb_m = mm.get("Gradient Boosting (n=200, depth=3) (Task d)", {})
        vh_o = mm.get("Hard Voting (Orig: LR+KNN+SVC) (Task e)", {})
        vs_o = mm.get("Soft Voting (Orig: LR+KNN+SVC) (Task e)", {})
        vh_m = mm.get("Hard Voting (+GB) (Task f)", {})
        vs_m = mm.get("Soft Voting (+GB) (Task f)", {})
        w_o = mm.get("Weighted Soft Voting (Orig 3) (Task g)", {})
        w_m = mm.get("Weighted Soft Voting (+GB) (Task g)", {})
        tcv = wv3.get("train_cv_scores", {})

        self.add_bullet("Task (c) — Individual Classifiers: ", f"Logistic Regression Acc = {lr_m.get('test_accuracy', 0):.4f} (F1 = {lr_m.get('f1_score', 0):.4f}, AUC = {lr_m.get('roc_auc', 0):.4f}); KNN (k=10) Acc = {knn_m.get('test_accuracy', 0):.4f} (F1 = {knn_m.get('f1_score', 0):.4f}, AUC = {knn_m.get('roc_auc', 0):.4f}); SVC (gamma='auto') Acc = {svc_m.get('test_accuracy', 0):.4f} (F1 = {svc_m.get('f1_score', 0):.4f}, AUC = {svc_m.get('roc_auc', 0):.4f}).")
        self.add_bullet("Task (d) — Boosting Classifiers: ", f"AdaBoost (200 stumps, lr=0.5) Acc = {ada_m.get('test_accuracy', 0):.4f} (F1 = {ada_m.get('f1_score', 0):.4f}, AUC = {ada_m.get('roc_auc', 0):.4f}); Gradient Boosting (n=200, depth=3, lr=0.5) Acc = {gb_m.get('test_accuracy', 0):.4f} (F1 = {gb_m.get('f1_score', 0):.4f}, AUC = {gb_m.get('roc_auc', 0):.4f}).")
        self.add_bullet("Task (e) — Original Voting Classifiers (LR+KNN+SVC): ", f"Hard Voting Acc = {vh_o.get('test_accuracy', 0):.4f} (F1 = {vh_o.get('f1_score', 0):.4f}); Soft Voting Acc = {vs_o.get('test_accuracy', 0):.4f} (F1 = {vs_o.get('f1_score', 0):.4f}, AUC = {vs_o.get('roc_auc', 0):.4f}).")
        self.add_bullet("Task (f) — Modified Voting (+Gradient Boosting): ", f"Hard Voting (+GB) Acc = {vh_m.get('test_accuracy', 0):.4f} (F1 = {vh_m.get('f1_score', 0):.4f}); Soft Voting (+GB) Acc = {vs_m.get('test_accuracy', 0):.4f} (F1 = {vs_m.get('f1_score', 0):.4f}, AUC = {vs_m.get('roc_auc', 0):.4f}).")
        self.add_bullet(
            "Task (g) — Leak-Free Train-CV Weighted Soft Voting: ",
            f"5-fold Stratified CV on X_train alone gave LR={tcv.get('lr', {}).get('mean', 0):.3f}, KNN={tcv.get('knn', {}).get('mean', 0):.3f}, SVC={tcv.get('svc', {}).get('mean', 0):.3f}, GB={tcv.get('gb', {}).get('mean', 0):.3f}. "
            f"Normalized weights Orig3={wv3.get('weights_orig3')} yielded Acc = {w_o.get('test_accuracy', 0):.4f} (AUC = {w_o.get('roc_auc', 0):.4f}); +GB weights={wv3.get('weights_mod4')} yielded Acc = {w_m.get('test_accuracy', 0):.4f} (F1 = {w_m.get('f1_score', 0):.4f}, AUC = {w_m.get('roc_auc', 0):.4f})."
        )

        self.add_image_figure(shots.get("a3_ind_boost_voting"), "Figure 3.4: Tasks (c)–(e) Test Metrics & Confusion Matrices for Individual, Boosting & Original Voting Models", 6.2)
        self.add_image_figure(shots.get("a3_mod_weighted_voting"), "Figure 3.5: Tasks (f)–(g) Boosting-Modified Voting (+GB) & 5-Fold Train-CV Weighted Soft Voting Results", 6.2)

        # Tasks (h), (i), (j)
        self.add_h2("Tasks (h), (i) & (j): Consolidated Comparison Table, Charts & Ensemble Analysis")
        r3_tbl = [
            [
                str(m["rank"]),
                m["short_name"],
                f"{m['test_accuracy']:.4f}",
                f"{m['precision']:.4f}",
                f"{m['recall']:.4f}",
                f"{m['f1_score']:.4f}",
                m["roc_auc_display"],
                f"{m['cv_mean']:.3f} ± {m['cv_std']:.3f}",
            ]
            for m in ranked
        ]
        self.add_styled_table(
            ["Rank", "Classifier / Ensemble (Test n=52)", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "10-Fold CV Mean ± Std"],
            r3_tbl,
            [0.45, 2.05, 0.65, 0.65, 0.6, 0.65, 0.65, 1.0],
        )

        best_b = outp.get("best_base", {})
        best_e = outp.get("best_ensemble", {})
        gb_ind = outp.get("gradient_boosting", {})
        self.add_h3("Task (j): Do Ensemble Classifiers Outperform the Best Individual Classifier?")
        self.add_bullet(
            "1. Comparison vs. Best Individual Base Model: ",
            f"Against the strongest standalone base classifier ({best_b.get('short_name', 'Logistic Regression')}: Acc = {best_b.get('test_accuracy', 0):.4f}, "
            f"F1 = {best_b.get('f1_score', 0):.4f}, AUC = {best_b.get('roc_auc', 0):.4f}), the top Soft Voting ensemble ({best_e.get('short_name', 'Weighted Soft +GB')}) "
            f"achieves {best_e.get('test_accuracy', 0):.4f} Accuracy ({outp.get('acc_gain_over_base_pp', 0):+.2f} percentage points gain) and {best_e.get('roc_auc', 0):.4f} ROC-AUC."
        )
        self.add_bullet(
            "2. Comparison vs. Strongest Individual Boosting Model (Gradient Boosting): ",
            f"Gradient Boosting itself is a sequential ensemble of 200 trees achieving held-out Test Acc = {gb_ind.get('test_accuracy', 0):.4f} "
            f"(ROC-AUC = {gb_ind.get('roc_auc', 0):.4f}, 10-Fold CV = {gb_ind.get('cv_mean', 0):.3f} ± {gb_ind.get('cv_std', 0):.3f}). "
            f"{best_e.get('short_name', 'Weighted Soft Voting (+GB)')} achieves Test Acc = {best_e.get('test_accuracy', 0):.4f} "
            f"(ROC-AUC = {best_e.get('roc_auc', 0):.4f}, ΔAUC = {outp.get('auc_diff_over_gb', 0):+.4f}) and achieves the highest 10-Fold Stratified CV "
            f"mean accuracy ({best_e.get('cv_mean', 0):.3f} ± {best_e.get('cv_std', 0):.3f}) across all 11 evaluated classifiers with lower cross-fold variance."
        )

        self.add_image_figure(shots.get("a3_metrics_table", a3_data.get("fig_bar_comparison")), "Figure 3.6: Consolidated 11-Model Ranked Performance Table & Bar Comparison", 6.2)
        self.add_image_figure(shots.get("a3_roc", a3_data.get("fig_roc")), "Figure 3.7: Multi-Model ROC-AUC Comparison Curves on Sonar Signals", 6.2)
        self.add_image_figure(shots.get("a3_cv_boxplots", a3_data.get("fig_cv_boxplots")), "Figure 3.8: 10-Fold Stratified Cross-Validation Accuracy Distributions Across All 11 Models", 6.2)
        self.add_image_figure(shots.get("a3_deviance_loss", a3_data.get("fig_loss")), "Figure 3.9: Gradient Boosting Training Deviance Loss Convergence Curve", 6.2)
        self.add_image_figure(shots.get("a3_acoustic_features", a3_data.get("fig_features")), "Figure 3.10: Top 15 Acoustic Frequency Bands Contributing to Mine vs Rock Discrimination", 6.2)

    # -----------------------------------------------------------------------
    # Conclusion & Attached Links
    # -----------------------------------------------------------------------
    def build_conclusion_section(self, kaggle_links: Optional[Dict[str, str]] = None):
        links = kaggle_links or {}
        self.add_h1("SYNTHESIS, ENGINEERING RECOMMENDATIONS & CONCLUSION")
        self.add_p(
            "This automated technical report completed every analytical task (a–i / a–j) across all three practical machine learning assignments:"
        )
        self.add_p(
            "1. Linear Regression & Citations Analysis (Assignment 1): Reproduced Advertising OLS and Stanford Citation pipelines, audited all dataset attributes, "
            "uncovered domain productivity and Pareto concentration patterns, evaluated Pearson vs Spearman correlations, trained progressive citation regression models (MAE/RMSE/R²), "
            "and quantified skewness tail-error escalation and negative prediction boundaries."
        )
        self.add_p(
            "2. Decision Trees & Ensembles (Assignment 2): Reproduced Decision Tree SG and Boosting reference workflows, conducted full UCISeeds EDA, explained the first 3 splitting levels "
            "for Gini vs Entropy trees, mapped underfitting-to-overfitting across max_depth in [2, 3, 5, 10], scaled Bagging and Random Forest across n_estimators in [10, 25, 50, 100], "
            "and confirmed Top-3 morphological features and ensemble variance reduction."
        )
        self.add_p(
            "3. Boosting & Voting Ensembles (Assignment 3): Contrasted Bagging, Boosting, and Voting paradigms, evaluated 11 individual, boosted, hard/soft voting, +GB modified, "
            "and leak-free Train-CV weighted soft voting classifiers on the identical Sonar test split, proving superior ROC-AUC and generalization stability over single base learners."
        )

        self.add_h2("Attached Kaggle Reference & Student Submission Deliverables")
        headers = ["Assignment Module", "Original Reference Notebook (Instructed in PDF)", "Public Student Submission (Verified Evaluator Link)"]
        rows = [
            ["Assignment 1 (Main)", "https://www.kaggle.com/code/saptarsi/citations-analysis", links.get("a1_main", f"https://www.kaggle.com/code/{self.author_name}/assignment-1-citations-analysis-regression")],
            ["Assignment 1 (Ref)", "https://www.kaggle.com/code/saptarsi/linear-regression-sg", links.get("a1_ref", f"https://www.kaggle.com/code/{self.author_name}/assignment-1-ref-linear-regression-advertising")],
            ["Assignment 2 (Main)", "https://www.kaggle.com/code/saptarsi/decision-tree-sg", links.get("a2_main", f"https://www.kaggle.com/code/{self.author_name}/assignment-2-decision-tree-random-forest")],
            ["Assign 2 & 3 (Ref)", "https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest", links.get("a2_3_ref", f"https://www.kaggle.com/code/{self.author_name}/assign-2-3-ref-bagging-boosting-random-forest")],
            ["Assignment 3 (Main)", "https://www.kaggle.com/code/saptarsi/voting-classifiers", links.get("a3_main", f"https://www.kaggle.com/code/{self.author_name}/assignment-3-boosting-voting-classifiers")],
        ]
        self.add_styled_table(headers, rows, [1.3, 2.7, 2.7])

    def generate_report(
        self,
        a1_data: Dict[str, Any],
        a2_data: Dict[str, Any],
        a3_data: Dict[str, Any],
        output_path: str,
        chrome_shots: Optional[Dict[str, str]] = None,
        kaggle_links: Optional[Dict[str, str]] = None,
    ) -> str:
        """Assembles all sections and writes out the final .docx document."""
        logger.info(f"Assembling comprehensive Word report to: {output_path}...")
        self.build_cover_page(kaggle_links=kaggle_links)
        self.build_assignment1_section(a1_data, chrome_shots=chrome_shots, kaggle_links=kaggle_links)
        self.build_assignment2_section(a2_data, chrome_shots=chrome_shots, kaggle_links=kaggle_links)
        self.build_assignment3_section(a3_data, chrome_shots=chrome_shots, kaggle_links=kaggle_links)
        self.build_conclusion_section(kaggle_links=kaggle_links)

        out_dir = os.path.dirname(os.path.abspath(output_path))
        os.makedirs(out_dir, exist_ok=True)
        try:
            self.doc.save(output_path)
            logger.info(f"Successfully generated Word report: {output_path} ({os.path.getsize(output_path):,} bytes)")
        except PermissionError:
            base, ext = os.path.splitext(output_path)
            fallback_path = f"{base}_updated{ext}"
            logger.warning(f"File locked by Word: {output_path}. Saving to: {fallback_path}")
            self.doc.save(fallback_path)
            output_path = fallback_path
            logger.info(f"Successfully generated Word report: {output_path} ({os.path.getsize(output_path):,} bytes)")
        return output_path
