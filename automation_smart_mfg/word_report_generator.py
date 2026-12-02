"""Word (.docx) Report Generator for Smart Manufacturing Assignment."""

import os
import logging
from typing import Dict, Any, List, Optional

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

logger = logging.getLogger("SmartMfgWordReport")


class SmartMfgWordReportBuilder:
    """Compiles Smart_Manufacturing_Assignment_Report.docx."""

    def __init__(self, docx_path: str, author_name: str = "Data Science Intern"):
        self.docx_path = os.path.abspath(docx_path)
        os.makedirs(os.path.dirname(self.docx_path), exist_ok=True)
        self.author_name = author_name
        self.doc = Document()
        for sec in self.doc.sections:
            sec.top_margin = Inches(0.8)
            sec.bottom_margin = Inches(0.8)
            sec.left_margin = Inches(0.8)
            sec.right_margin = Inches(0.8)

    def _add_table(self, headers: List[str], rows: List[List[Any]]) -> None:
        t = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, h in enumerate(headers):
            c = t.rows[0].cells[j]
            c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="1B365D"/>'))
            run = c.paragraphs[0].add_run(str(h))
            run.bold = True
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for i, rv in enumerate(rows):
            for j, v in enumerate(rv):
                c = t.rows[i + 1].cells[j]
                if i % 2 == 1:
                    c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>'))
                run = c.paragraphs[0].add_run(str(v))
                run.font.size = Pt(8.8)
                run.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
        self.doc.add_paragraph()

    def _add_figure(self, path: Optional[str], caption: str) -> None:
        if not path or not os.path.exists(path):
            return
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Inches(6.4))
        pc = self.doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = pc.add_run(caption)
        rc.italic = True
        rc.font.size = Pt(8.8)

    def build(self, results: Dict[str, Any], chrome_shots: Dict[str, str]) -> str:
        meta = results["metadata"]
        res_df = results["task_b"]["results_df"]
        cost_df = results["task_c"]["cost_df"]
        tc = results["task_c"]

        p0 = self.doc.add_paragraph()
        r0 = p0.add_run("SMART MANUFACTURING: PREDICTIVE MAINTENANCE & DECISION POLICY")
        r0.bold = True
        r0.font.size = Pt(18)
        r0.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

        p1 = self.doc.add_paragraph()
        r1 = p1.add_run(
            f"Author: {self.author_name} | Dataset: {meta['title']} ({meta['rows']:,} x {meta['columns']}) | "
            f"Best Model: {tc['best_model_name']} (PR-AUC {res_df.iloc[0]['PR_AUC']:.4f})"
        )
        r1.font.size = Pt(10.5)
        r1.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)

        self._add_figure(chrome_shots.get("live_uci"), "Figure 0: Live UCI AI4I 2020 dataset page captured in PC Google Chrome.")
        self._add_table(
            ["Model (Task B)", "Accuracy", "Precision", "Recall", "F1", "ROC_AUC", "PR_AUC"],
            [[r["Model"], f"{r['Accuracy']:.4f}", f"{r['Precision']:.4f}", f"{r['Recall']:.4f}", f"{r['F1']:.4f}", f"{r['ROC_AUC']:.4f}", f"{r['PR_AUC']:.4f}"] for _, r in res_df.iterrows()],
        )
        self._add_figure(chrome_shots.get("task_a"), "Figure 1 (Task A): PC Chrome capture — Integrity check, domain features & split.")
        self._add_figure(chrome_shots.get("task_b"), "Figure 2 (Task B): PC Chrome capture — PR-AUC & ROC-AUC comparative evaluation.")
        self._add_table(
            ["Threshold", "TP", "FP", "FN", "TN", "Recall", "Precision", "Total_Cost_INR"],
            [[r["Threshold"], r["TP"], r["FP"], r["FN"], r["TN"], r["Recall"], r["Precision"], f"{r['Total_Cost_INR']:,}"] for _, r in cost_df.iterrows()],
        )
        self._add_figure(chrome_shots.get("task_c"), "Figure 3 (Task C): PC Chrome capture — Cost threshold sweep & optimal confusion matrix.")
        self._add_figure(chrome_shots.get("task_d"), "Figure 4 (Task D): PC Chrome capture — Feature importances & shop-floor policy.")
        self._add_figure(chrome_shots.get("part2"), "Figure 5 (Part 2 Q1–Q2): PC Chrome capture — Exam Q1 quarantine & Q2 trade-off verification.")

        self.doc.save(self.docx_path)
        logger.info(f"Generated Word report: {self.docx_path} ({os.path.getsize(self.docx_path):,} bytes)")
        return self.docx_path
