"""Descriptive analytics on the cleaned visit table (no model scores)."""
from __future__ import annotations
import calendar
import numpy as np
import pandas as pd
from .config import AGE_LABELS

RETURN_COLS = ("revisit_30", "revisit_90", "revisit_180")

def prepare_visits(df: pd.DataFrame, patient_days: pd.DataFrame) -> pd.DataFrame:
    """Add the derived columns every page needs and attach the observed return labels."""
    v = df.copy()
    v["visit_year"] = v.visit_date.dt.year
    v["visit_month_start"] = v.visit_date.dt.to_period("M").dt.to_timestamp()
    v["care_setting"] = np.where(v.is_inpatient, "Inpatient", "Outpatient")
    ordered = v.sort_values(["patient_id", "visit_date"])
    gap = ordered.groupby("patient_id").visit_date.diff().dt.days.reindex(v.index)
    v["days_since_prev_visit"] = gap.where(~v.patient_id_surrogate)
    labels = patient_days[["patient_id", "visit_date", *RETURN_COLS]].copy()
    for col in RETURN_COLS:
        labels[col] = labels[col].astype("float")
    return v.merge(labels, on=["patient_id", "visit_date"], how="left")

def _day_level(frame):
    return frame[~frame.patient_id_surrogate].drop_duplicates(["patient_id", "visit_date"])

def dataset_kpis(frame):
    ident = frame[~frame.patient_id_surrogate]
    n = max(len(frame), 1)
    return dict(records=len(frame), patients=int(ident.patient_id.nunique()), visit_days=len(_day_level(frame)),
                median_age=float(frame.age.median()) if len(frame) else float("nan"),
                female_share=float((frame.gender == "F").sum() / n * 100), inpatient_share=float(frame.is_inpatient.sum() / n * 100),
                avg_claim=float(frame.total_claim.mean()) if len(frame) else float("nan"),
                total_claim=float(frame.total_claim.sum()),
                date_min=frame.visit_date.min() if len(frame) else pd.NaT, date_max=frame.visit_date.max() if len(frame) else pd.NaT)

def monthly_trend(frame):
    return frame.groupby("visit_month_start").size().rename("claims").reset_index()

def monthly_cost(frame):
    return frame.groupby("visit_month_start").total_claim.sum().rename("total_claim").reset_index()

def age_distribution(frame):
    return frame[["age", "gender"]].assign(gender=lambda x: x.gender.fillna("Unknown"))

def age_group_summary(frame):
    out = (frame.groupby("age_group").agg(visits=("total_claim", "size"), patients=("patient_id", "nunique"), avg_claim=("total_claim", "mean"))
                .reindex(AGE_LABELS).reset_index())
    out["share"] = out.visits / max(out.visits.sum(), 1) * 100
    return out

def top_diagnoses(frame, n=10):
    known = frame[frame.disease_category != "UNSPECIFIED"]
    return known.disease_category.value_counts().head(n).rename_axis("disease_category").reset_index(name="visits")

def cost_by_diagnosis(frame, n=10):
    known = frame[frame.disease_category != "UNSPECIFIED"]
    return (known.groupby("disease_category").total_claim.agg(total_claim="sum", avg_claim="mean").sort_values("total_claim", ascending=False)
                 .head(n).reset_index())

def utilization_heatmap(frame):
    heat = pd.crosstab(frame.visit_date.dt.day_name().str[:3], frame.visit_date.dt.month)
    heat = heat.reindex(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]).fillna(0)
    heat.columns = [calendar.month_abbr[m] for m in heat.columns]
    return heat

def return_rate(frame, days):
    """(rate in %, patient-days whose follow-up window has fully elapsed), identified patients only."""
    x = _day_level(frame)[f"revisit_{days}"].dropna()
    return (float(x.mean() * 100) if len(x) else float("nan")), int(len(x))

def return_rate_by_year(frame, horizon=30, min_days=200):
    col = f"revisit_{horizon}"
    x = _day_level(frame).dropna(subset=[col])
    out = x.groupby("visit_year")[col].agg(rate=lambda s: s.mean() * 100, n="size").reset_index().rename(columns={"visit_year": "year"})
    return out[out.n >= min_days]

def return_rate_by_age(frame, horizon=30):
    col = f"revisit_{horizon}"
    x = _day_level(frame).dropna(subset=[col])
    return x.groupby("age_group")[col].mean().mul(100).reindex(AGE_LABELS).rename("rate").reset_index()

def cost_by_chapter(frame):
    return frame.groupby("icd10_chapter").agg(total_claim=("total_claim", "sum"), avg_claim=("total_claim", "mean")).reset_index()

def correlation_matrix(frame, columns):
    return frame[columns].corr(method="spearman")
