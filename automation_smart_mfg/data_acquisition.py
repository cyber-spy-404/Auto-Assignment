"""Data Acquisition & Integrity Module for UCI AI4I 2020 Predictive Maintenance Dataset."""

import os
import hashlib
import logging
import datetime
import urllib.request
from typing import Dict, Any
import pandas as pd

logger = logging.getLogger("SmartMfgDataAcquisition")


class SmartMfgDatasetManager:
    """Downloads, caches, and verifies the UCI AI4I 2020 Predictive Maintenance dataset."""

    DATASET_META: Dict[str, str] = {
        "title": "AI4I 2020 Predictive Maintenance Dataset",
        "uci_page_url": "https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset",
        "csv_url": "https://archive.ics.uci.edu/ml/machine-learning-databases/00601/ai4i2020.csv",
        "license": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
        "domain": "Smart Manufacturing & Industrial Predictive Maintenance",
    }

    def __init__(self, dataset_dir: str):
        self.dataset_dir = os.path.abspath(dataset_dir)
        os.makedirs(self.dataset_dir, exist_ok=True)
        self.csv_path = os.path.join(self.dataset_dir, "ai4i2020.csv")

    @staticmethod
    def _sha256(path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def acquire(self, force_download: bool = False) -> Dict[str, Any]:
        """Acquires ai4i2020.csv and asserts 0 missing values and 0 duplicates."""
        if force_download or not os.path.exists(self.csv_path) or os.path.getsize(self.csv_path) < 100_000:
            logger.info(f"Downloading AI4I 2020 dataset from {self.DATASET_META['csv_url']}...")
            req = urllib.request.Request(
                self.DATASET_META["csv_url"],
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp, open(self.csv_path, "wb") as out_f:
                out_f.write(resp.read())

        df = pd.read_csv(self.csv_path)
        assert int(df.isna().sum().sum()) == 0, "Dataset integrity failure: missing values detected!"
        assert int(df.duplicated().sum()) == 0, "Dataset integrity failure: duplicate rows detected!"

        meta = dict(self.DATASET_META)
        meta.update(
            {
                "download_date": datetime.date.today().isoformat(),
                "csv_path": self.csv_path,
                "sha256": self._sha256(self.csv_path),
                "rows": int(df.shape[0]),
                "columns": int(df.shape[1]),
                "failure_rate": round(float(df["Machine failure"].mean()), 4),
            }
        )
        logger.info(
            f"Verified ai4i2020.csv: {meta['rows']:,} x {meta['columns']} "
            f"| 0 nulls | 0 dupes | failure rate={meta['failure_rate']:.4f}"
        )
        return {"metadata": meta, "df": df}
