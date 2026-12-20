"""Paths and constants. The dashboard reads the files the notebook writes into `cleaning_outputs/`."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV = ROOT / "cleaning_outputs" / "cleaned_data.csv"
PATIENT_DAYS_CSV = ROOT / "cleaning_outputs" / "observed_patient_days.csv"
EMBLEM_PATH = ROOT / "carelytics-emblem.png"
AGE_LABELS = ["0-17", "18-34", "35-49", "50-64", "65+"]
PALETTE = dict(plum="#4A2548", ink="#3E1F3C", cream="#FAF5ED", sand="#F2E6D7", blush="#E8D3DA",
               lime="#D9EF57", mauve="#B98CAE", gold="#B8862F", rose="#A65A63")
# Columns that may be exported: clinical and financial fields only, never identifiers.
EXPORT_COLUMNS = ["visit_date", "age", "age_group", "gender", "disease_category", "icd10_chapter", "care_setting",
                  "length_of_stay", "drugs_amount", "outpatient_amount", "inpatient_amount", "service_amount", "total_claim"]
