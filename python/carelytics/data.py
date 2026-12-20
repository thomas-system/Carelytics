"""Load the cleaned tables written by the notebook and prepare the visit table."""
from __future__ import annotations
import pandas as pd
from . import analytics
from .config import CLEAN_CSV, PATIENT_DAYS_CSV

def build_data_bundle() -> dict:
    for path in (CLEAN_CSV, PATIENT_DAYS_CSV):
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path}")
    df = pd.read_csv(CLEAN_CSV, low_memory=False, parse_dates=["visit_date", "discharge_date"])
    for col in ["patient_id_surrogate", "is_inpatient", "age_imputed", "gender_imputed"]:
        df[col] = df[col].astype(bool)
    days = pd.read_csv(PATIENT_DAYS_CSV, parse_dates=["visit_date"])
    return {"visits": analytics.prepare_visits(df, days), "patient_days": days}
