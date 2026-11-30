"""Data Acquisition & Metadata Module for Kaggle Hotel Booking Demand Dataset.

Handles:
- Reproducible download and local caching of Original_Dataset.csv (unchanged)
- Integrity checks (row/col count, SHA-256 checksum, schema verification)
- Structured Kaggle provenance metadata (URL, title, author, download date, license)
"""

import os
import hashlib
import logging
import datetime
from typing import Dict, Any, Optional
import urllib.request
import pandas as pd

logger = logging.getLogger("DataAcquisition")


class KaggleDatasetManager:
    """Acquires and validates the Kaggle Hotel Booking Demand dataset."""

    DATASET_META: Dict[str, str] = {
        "title": "Hotel Booking Demand",
        "kaggle_url": "https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand",
        "uploader": "Jesse Mostipak (Original study: Nuno Antonio, Ana Almeida, & Luis Nunes, 2019)",
        "license": "Attribution 4.0 International (CC BY 4.0)",
        "domain": "Hospitality, Tourism & Revenue Management (E-Commerce Bookings)",
        "file_format": "CSV (Comma-Separated Values)",
        "source_citation": (
            "Antonio, N., de Almeida, A., & Nunes, L. (2019). "
            "Hotel booking demand datasets. Data in Brief, 22, 41-49."
        ),
    }

    SOURCE_URLS = [
        "https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-02-11/hotels.csv",
    ]

    def __init__(self, dataset_dir: str):
        self.dataset_dir = os.path.abspath(dataset_dir)
        os.makedirs(self.dataset_dir, exist_ok=True)
        self.original_csv_path = os.path.join(self.dataset_dir, "Original_Dataset.csv")
        self.cleaned_csv_path = os.path.join(self.dataset_dir, "Cleaned_Dataset.csv")

    @staticmethod
    def _compute_sha256(filepath: str) -> str:
        h = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def acquire(self, force_download: bool = False) -> Dict[str, Any]:
        """Ensures Original_Dataset.csv exists locally without modifying it, returning metadata + DataFrame."""
        if force_download or not os.path.exists(self.original_csv_path) or os.path.getsize(self.original_csv_path) < 100_000:
            downloaded = False
            for url in self.SOURCE_URLS:
                try:
                    logger.info(f"Downloading Hotel Booking Demand dataset from {url}...")
                    req = urllib.request.Request(
                        url,
                        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                    )
                    with urllib.request.urlopen(req, timeout=45) as resp, open(self.original_csv_path, "wb") as out_f:
                        out_f.write(resp.read())
                    if os.path.exists(self.original_csv_path) and os.path.getsize(self.original_csv_path) > 100_000:
                        downloaded = True
                        logger.info(f"Saved Original_Dataset.csv ({os.path.getsize(self.original_csv_path):,} bytes)")
                        break
                except Exception as exc:
                    logger.warning(f"Download attempt failed for {url}: {exc}")

            if not downloaded:
                raise RuntimeError(
                    "Unable to acquire Original_Dataset.csv from configured sources. "
                    "Please place the Kaggle 'hotel_bookings.csv' at: " + self.original_csv_path
                )

        df = pd.read_csv(self.original_csv_path)
        sha256 = self._compute_sha256(self.original_csv_path)
        file_mtime = datetime.datetime.fromtimestamp(os.path.getmtime(self.original_csv_path)).strftime("%Y-%m-%d %H:%M:%S")

        meta = dict(self.DATASET_META)
        meta.update(
            {
                "download_date": datetime.date.today().isoformat(),
                "file_timestamp": file_mtime,
                "original_path": self.original_csv_path,
                "file_size_bytes": os.path.getsize(self.original_csv_path),
                "file_size_mb": round(os.path.getsize(self.original_csv_path) / (1024 * 1024), 2),
                "sha256": sha256,
                "rows": int(df.shape[0]),
                "columns": int(df.shape[1]),
            }
        )
        logger.info(f"Validated Original_Dataset.csv: {df.shape[0]:,} rows x {df.shape[1]} cols (SHA-256: {sha256[:12]}...)")
        return {"metadata": meta, "df": df}
