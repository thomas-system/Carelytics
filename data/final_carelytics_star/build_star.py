"""
Rebuild the 8 Carelytics star-schema CSVs from cleaning_outputs/cleaned_data.csv.

Usage:
    python build_star.py <cleaning_outputs_dir> <out_dir> [<old_star_dir>]

- <cleaning_outputs_dir> must contain cleaned_data.csv and observed_patient_days.csv
- <old_star_dir> (optional) keeps the old surrogate keys stable where the member still exists
Output file names and column names are identical to the previous star folder,
so the relationships in Power BI do not break.
"""
import os
import sys
import numpy as np
import pandas as pd

src, out = sys.argv[1], sys.argv[2]
old = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(out, exist_ok=True)

c = pd.read_csv(os.path.join(src, "cleaned_data.csv"), low_memory=False,
                parse_dates=["visit_date", "discharge_date"])
o = pd.read_csv(os.path.join(src, "observed_patient_days.csv"), low_memory=False)
assert c.source_row_id.is_unique


def load_old(name):
    if old and os.path.exists(os.path.join(old, name)):
        return pd.read_csv(os.path.join(old, name), low_memory=False, keep_default_na=False)
    return None


def assign_keys(df, natural, key, old_df):
    """Keep old keys for members that still exist; give new members max+1..."""
    df = df.copy()
    nxt = 1
    if old_df is not None and len(old_df):
        o2 = old_df[natural + [key]].copy()
        o2[key] = o2[key].astype(int)
        for col in natural:
            o2[col] = o2[col].astype(str)
        o2 = o2.drop_duplicates(natural)
        d2 = df[natural].astype(str)
        d2["_row"] = np.arange(len(df))
        j = d2.merge(o2, on=natural, how="left").sort_values("_row")
        df[key] = j[key].values
        nxt = int(o2[key].max()) + 1
    else:
        df[key] = np.nan
    miss = df[key].isna()
    df.loc[miss, key] = np.arange(nxt, nxt + miss.sum())
    df[key] = df[key].astype(int)
    return df


# ---------------- dim_source
src_d = (c[["source_year", "source_month", "source_sheet"]].drop_duplicates()
         .rename(columns={"source_year": "Source_Year", "source_month": "Source_Month",
                          "source_sheet": "Source_Sheet"}))
src_d = assign_keys(src_d, ["Source_Year", "Source_Month", "Source_Sheet"], "Source_Key",
                    load_old("dim_source.csv"))
src_d = src_d.sort_values("Source_Key")[["Source_Key", "Source_Year", "Source_Month", "Source_Sheet"]]

# ---------------- dim_patient  (one row per patient; age = age at first visit)
first = (c.sort_values(["patient_id", "visit_date", "visit_number", "source_row_id"])
          .groupby("patient_id", as_index=False).first())
gender_map = {"F": "FEMALE", "M": "MALE"}
pat = pd.DataFrame({
    "Patient_ID": first.patient_id,
    "Age": first.age_at_visit.round().astype(int),
    "Gender": first.gender.map(gender_map).fillna(first.gender),
})
pat = assign_keys(pat, ["Patient_ID"], "Patient_Key", load_old("dim_patient.csv"))
pat = pat.sort_values("Patient_Key")[["Patient_Key", "Patient_ID", "Age", "Gender"]]

# ---------------- dim_diagnosis
dcols = {"diagnosis_text": "Diagnosis_Text", "diagnosis_clean": "Diagnosis_Clean",
         "disease_category": "Disease_Category", "target_disease_fine": "Target_Disease_Fine",
         "target_disease_coarse": "Target_Disease_Coarse"}
cc = c.copy()
# the previous star wrote the literal NULL for the unspecified diagnosis text
cc["diagnosis_clean"] = cc["diagnosis_clean"].where(cc["diagnosis_clean"] != "UNSPECIFIED", "NULL")
# same convention for the disease columns, so Power BI filters/visuals built on the old star keep working
for _col in ("disease_category", "target_disease_coarse"):
    cc[_col] = cc[_col].where(cc[_col] != "UNSPECIFIED", "NULL")
dg = cc[list(dcols)].rename(columns=dcols).drop_duplicates().reset_index(drop=True)
nat = list(dcols.values())
dg = assign_keys(dg, nat, "Diagnosis_Key", load_old("dim_diagnosis.csv"))
dg = dg.sort_values("Diagnosis_Key")[["Diagnosis_Key"] + nat]

# ---------------- dim_icd10 + bridge_visit_icd10
long = c[["source_row_id", "icd10_codes"]].copy()
long["ICD10_Code"] = long.icd10_codes.str.split(",")
long = long.explode("ICD10_Code")
long["ICD10_Code"] = long.ICD10_Code.str.strip()
long = long[long.ICD10_Code.notna() & (long.ICD10_Code != "")].drop_duplicates(["source_row_id", "ICD10_Code"])
old_ic = load_old("dim_icd10.csv")
chap = {}
if old_ic is not None:
    chap.update(dict(zip(old_ic.ICD10_Code, old_ic.ICD10_Chapter)))
single = c[~c.icd10_codes.str.contains(",", na=False)]
for k, v in single.groupby("icd10_codes").icd10_chapter.agg(lambda x: x.mode().iloc[0]).items():
    chap.setdefault(k, v)  # old dimension wins; new codes learn their chapter from single-code visits
icd = pd.DataFrame({"ICD10_Code": sorted(long.ICD10_Code.unique())})
icd["ICD10_Chapter"] = icd.ICD10_Code.map(chap)
missing = icd.ICD10_Chapter.isna().sum()
if missing:
    print(f"WARNING: {missing} ICD10 codes have no chapter -> 'Unknown'")
    icd["ICD10_Chapter"] = icd.ICD10_Chapter.fillna("Unknown")
icd = assign_keys(icd, ["ICD10_Code"], "ICD10_Key", old_ic)
icd = icd.sort_values("ICD10_Key")[["ICD10_Key", "ICD10_Code", "ICD10_Chapter"]]
b_icd = (long.merge(icd[["ICD10_Code", "ICD10_Key"]], on="ICD10_Code")
             .rename(columns={"source_row_id": "Visit_ID"})[["Visit_ID", "ICD10_Key"]]
             .sort_values(["Visit_ID", "ICD10_Key"]))

# ---------------- bridge_visit_diagnosis (1 row per visit)
b_dg = (cc[["source_row_id"] + list(dcols)].rename(columns=dcols).rename(columns={"source_row_id": "Visit_ID"})
        .merge(dg, on=nat)[["Visit_ID", "Diagnosis_Key"]].sort_values("Visit_ID"))
assert len(b_dg) == len(c)

# ---------------- dim_date
dates = pd.date_range("2015-01-01", "2025-12-31", freq="D")
dim_date = pd.DataFrame({
    "Date_ID": dates.strftime("%Y%m%d").astype(int),
    "Full_Date": dates.strftime("%Y-%m-%d"),
    "Year": dates.year, "Month_Number": dates.month,
    "Month_Name": dates.strftime("%B"),
    "Quarter": "Q" + dates.quarter.astype(str),
})
assert c.visit_date.min() >= dates.min() and c.visit_date.max() <= dates.max()
assert c.discharge_date.min() >= dates.min() and c.discharge_date.max() <= dates.max()

# ---------------- fact_visits
f = c.merge(pat[["Patient_ID", "Patient_Key"]], left_on="patient_id", right_on="Patient_ID", how="left")
f = f.merge(src_d.rename(columns={"Source_Year": "source_year", "Source_Month": "source_month",
                                  "Source_Sheet": "source_sheet"}),
            on=["source_year", "source_month", "source_sheet"], how="left")
# observed return flags live at patient-day level in the notebook; put each flag on the FIRST visit of that
# patient-day only, so an average over fact rows equals the notebook's patient-day rate.
flags = o[["patient_id", "visit_date", "revisit_30", "revisit_90", "revisit_180"]].copy()
flags["visit_date"] = pd.to_datetime(flags.visit_date)
f = f.merge(flags, on=["patient_id", "visit_date"], how="left")
f = f.sort_values(["patient_id", "visit_date", "visit_number", "source_row_id"])
dup = f.duplicated(["patient_id", "visit_date"], keep="first")
for k in ["revisit_30", "revisit_90", "revisit_180"]:
    f.loc[dup, k] = np.nan
f = f.sort_values("source_row_id")

fact = pd.DataFrame({
    "Visit_ID": f.source_row_id,
    "Patient_Key": f.Patient_Key,
    "Visit_Date_ID": f.visit_date.dt.strftime("%Y%m%d").astype(int),
    "Discharge_Date_ID": f.discharge_date.dt.strftime("%Y%m%d").astype(int),
    "Source_Key": f.Source_Key,
    "G_DRG": f.g_drg,
    "Drugs_Amount": f.drugs_amount.round(2),
    "Outpatient_Amount": f.outpatient_amount.round(2),
    "Inpatient_Amount": f.inpatient_amount.round(2),
    "Service_Amount": f.service_amount.round(2),
    "Total_Claim": f.total_claim.round(2),
    "Total_Visits": f.total_visits,
    "Visits_This_Year": f.visits_this_year,
    "Visit_Number": f.visit_number,
    "Revisit_30": f.revisit_30, "Revisit_90": f.revisit_90, "Revisit_180": f.revisit_180,
    "Age_at_Visit": f.age_at_visit.round().astype(int),
    "Has_Critical_Missing": (f.visit_date_estimated | f.age_imputed | f.gender_imputed),
    "Age_Source": np.where(f.age_imputed, "imputed", "recorded"),
    "Age_Conflict": f.age_conflict,
})
for k in ["Revisit_30", "Revisit_90", "Revisit_180"]:
    fact[k] = fact[k].map({True: "True", False: "False", "True": "True", "False": "False"})

# ---------------- integrity checks (referential)
assert fact.Patient_Key.notna().all() and fact.Source_Key.notna().all()
assert set(fact.Patient_Key) <= set(pat.Patient_Key)
assert set(fact.Source_Key) <= set(src_d.Source_Key)
assert set(fact.Visit_Date_ID) <= set(dim_date.Date_ID) and set(fact.Discharge_Date_ID) <= set(dim_date.Date_ID)
assert set(b_dg.Diagnosis_Key) <= set(dg.Diagnosis_Key)
assert set(b_icd.ICD10_Key) <= set(icd.ICD10_Key)
assert set(b_dg.Visit_ID) == set(fact.Visit_ID) and set(b_icd.Visit_ID) <= set(fact.Visit_ID)
assert fact.Visit_ID.is_unique and pat.Patient_ID.is_unique

tables = {"fact_visits": fact, "dim_patient": pat, "dim_diagnosis": dg, "dim_icd10": icd, "dim_date": dim_date,
          "dim_source": src_d, "bridge_visit_diagnosis": b_dg, "bridge_visit_icd10": b_icd}
for name, df in tables.items():
    df.to_csv(os.path.join(out, name + ".csv"), index=False)
    print(f"{name}.csv  {len(df):,} rows  cols={list(df.columns)}")
