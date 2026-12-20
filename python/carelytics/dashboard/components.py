"""Shared dashboard pieces: data bundle, sidebar filters, KPI cards, figure style."""
from __future__ import annotations
import html
import inspect
import pandas as pd
import streamlit as st
from .. import analytics
from ..config import AGE_LABELS, EXPORT_COLUMNS, PALETTE
from ..data import build_data_bundle

# Streamlit renamed use_container_width to width='stretch'; support both versions.
STRETCH = {"width": "stretch"} if "width" in inspect.signature(st.plotly_chart).parameters else {"use_container_width": True}

PAGES = ["Healthcare Overview", "Patient Analysis", "Diagnosis Analysis", "Hospital Utilization",
         "Revisit & Return Analysis", "Advanced Exploration"]

@st.cache_data(show_spinner="Loading the cleaned visit table...")
def get_bundle() -> dict:
    return build_data_bundle()

def apply_filters(frame: pd.DataFrame, flt: dict) -> pd.DataFrame:
    keep = pd.Series(True, index=frame.index)
    if flt.get("start"): keep &= frame.visit_date >= pd.Timestamp(flt["start"])
    if flt.get("end"): keep &= frame.visit_date < pd.Timestamp(flt["end"]) + pd.Timedelta(days=1)
    if flt.get("genders"): keep &= frame.gender.isin(flt["genders"])
    if flt.get("age_groups"): keep &= frame.age_group.isin(flt["age_groups"])
    if flt.get("settings"): keep &= frame.care_setting.isin(flt["settings"])
    if flt.get("chapter") and flt["chapter"] != "All chapters": keep &= frame.icd10_chapter == flt["chapter"]
    if flt.get("diseases"): keep &= frame.disease_category.isin(flt["diseases"])
    return frame[keep]

def sidebar_controls(bundle: dict):
    visits = bundle["visits"]
    with st.sidebar:
        st.markdown("### Carelytics")
        page = st.radio("Section", PAGES, key="page")
        st.markdown("---")
        lo, hi = visits.visit_date.min().date(), visits.visit_date.max().date()
        dates = st.date_input("Visit dates", (lo, hi), min_value=lo, max_value=hi, key="dates")
        start, end = (dates if isinstance(dates, (tuple, list)) and len(dates) == 2 else (lo, hi))
        genders = st.multiselect("Gender", ["F", "M"], key="genders")
        ages = st.multiselect("Age group", AGE_LABELS, key="ages")
        settings = st.multiselect("Care setting", ["Inpatient", "Outpatient"], key="settings")
        chapter = st.selectbox("ICD-10 chapter", ["All chapters", *sorted(visits.icd10_chapter.unique())], key="chapter")
        diseases = st.multiselect("Diagnosis", sorted(d for d in visits.disease_category.unique() if d != "UNSPECIFIED"), key="diseases")
    flt = dict(start=str(start), end=str(end), genders=genders, age_groups=ages, settings=settings, chapter=chapter, diseases=diseases)
    return page, flt

def kpi_row(items) -> None:
    cols = st.columns(len(items))
    for col, (label, value, note) in zip(cols, items):
        col.markdown(f'<div class="cl-kpi"><div class="l">{html.escape(label)}</div><div class="v">{html.escape(str(value))}</div>'
                     f'<div class="n">{html.escape(note)}</div></div>', unsafe_allow_html=True)

def style_figure(fig, height=380, legend=False):
    fig.update_layout(height=height, margin=dict(l=40, r=24, t=56, b=40), showlegend=legend, template="plotly_white",
                      font=dict(family="Segoe UI, Arial", size=12, color=PALETTE["ink"]),
                      title=dict(font=dict(family="Georgia, serif", size=15, color=PALETTE["plum"])),
                      colorway=[PALETTE[k] for k in ("plum", "rose", "gold", "mauve")],
                      paper_bgcolor="#FFFDF8", plot_bgcolor="#FFFDF8")
    return fig

def show(fig, height=380) -> None:
    st.plotly_chart(style_figure(fig, height, legend=len(fig.data) > 1), **STRETCH)

def empty_guard(visits: pd.DataFrame) -> bool:
    if visits.empty:
        st.warning("No records match the current filters. Widen the filters in the sidebar.")
        return True
    return False

def download_button(visits: pd.DataFrame) -> None:
    cols = [c for c in EXPORT_COLUMNS if c in visits.columns]
    st.download_button("Download filtered records (CSV)", visits[cols].to_csv(index=False).encode("utf-8"),
                       file_name="carelytics_filtered_records.csv", mime="text/csv")

def footer() -> None:
    st.markdown('<p class="cl-note">Carelytics &middot; descriptive analytics only. A "return" is a later observed visit, '
                'not a confirmed clinical readmission. Identifiers are hidden throughout.</p>', unsafe_allow_html=True)
