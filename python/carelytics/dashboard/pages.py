"""The six dashboard sections. Each renderer takes the filtered visit table and the filter dictionary."""
from __future__ import annotations
import plotly.express as px
import streamlit as st
from .. import analytics
from ..config import PALETTE
from .components import STRETCH, download_button, empty_guard, kpi_row, show

PLUM, GOLD, MAUVE = PALETTE["plum"], PALETTE["gold"], PALETTE["mauve"]

def render_overview(visits, filters):
    st.title("Healthcare Overview")
    if empty_guard(visits): return
    k = analytics.dataset_kpis(visits)
    kpi_row([("Visit records", f"{k['records']:,}", f"{k['date_min']:%b %Y} to {k['date_max']:%b %Y}"),
             ("Identified patients", f"{k['patients']:,}", "linked across visits"),
             ("Total claimed", f"{k['total_claim']:,.0f}", "source units"),
             ("Average claim", f"{k['avg_claim']:,.2f}", "per record"),
             ("30-day return", f"{analytics.return_rate(visits, 30)[0]:.1f}%", "observed later visit")])
    trend = analytics.monthly_trend(visits)
    fig = px.area(trend, x="visit_month_start", y="claims", labels={"visit_month_start": "Month", "claims": "Claim records"}, title="Monthly claim volume")
    fig.update_traces(line=dict(color=PLUM, width=2.2), fillcolor="rgba(74,37,72,0.12)")
    show(fig)
    left, right = st.columns(2)
    with left:
        fig = px.bar(analytics.top_diagnoses(visits, 8).sort_values("visits"), x="visits", y="disease_category", orientation="h", title="Top diagnoses by visits")
        fig.update_traces(marker_color=PLUM); show(fig, 360)
    with right:
        fig = px.line(analytics.monthly_cost(visits), x="visit_month_start", y="total_claim", title="Monthly claim value")
        fig.update_traces(line=dict(color=GOLD, width=2.2)); show(fig, 360)
    download_button(visits)

def render_patients(visits, filters):
    st.title("Patient Analysis")
    if empty_guard(visits): return
    k = analytics.dataset_kpis(visits)
    kpi_row([("Identified patients", f"{k['patients']:,}", ""), ("Median age", f"{k['median_age']:.0f}", "years"),
             ("Female share", f"{k['female_share']:.1f}%", "of records"), ("Visit days", f"{k['visit_days']:,}", "identified patients")])
    ages = analytics.age_distribution(visits)
    fig = px.histogram(ages, x="age", color="gender", nbins=44, barmode="overlay", opacity=0.72,
                       color_discrete_map={"F": PLUM, "M": GOLD, "Unknown": MAUVE}, title="Age distribution by gender")
    show(fig)
    groups = analytics.age_group_summary(visits)
    fig = px.bar(groups, x="age_group", y="visits", title="Visits by age group"); fig.update_traces(marker_color=PLUM); show(fig, 320)
    st.dataframe(groups.round({"share": 1, "avg_claim": 2}), hide_index=True, **STRETCH)

def render_diagnosis(visits, filters):
    st.title("Diagnosis Analysis")
    if empty_guard(visits): return
    left, right = st.columns(2)
    with left:
        fig = px.bar(analytics.top_diagnoses(visits, 10).sort_values("visits"), x="visits", y="disease_category", orientation="h", title="Top 10 by visits")
        fig.update_traces(marker_color=PLUM); show(fig, 430)
    with right:
        fig = px.bar(analytics.cost_by_diagnosis(visits, 10).sort_values("total_claim"), x="total_claim", y="disease_category", orientation="h", title="Top 10 by total claim value")
        fig.update_traces(marker_color=GOLD); show(fig, 430)
    st.dataframe(analytics.cost_by_diagnosis(visits, 15).round(1), hide_index=True, **STRETCH)

def render_utilization(visits, filters):
    st.title("Hospital Utilization")
    if empty_guard(visits): return
    heat = analytics.utilization_heatmap(visits)
    fig = px.imshow(heat, aspect="auto", color_continuous_scale=[[0, "#FBF7EF"], [0.5, "#C9A6C0"], [1, PLUM]],
                    labels=dict(x="Month", y="", color="Visits"), title="Visit volume by weekday and month")
    show(fig, 400)
    by_setting = visits.groupby("care_setting").agg(records=("total_claim", "size"), avg_claim=("total_claim", "mean"), avg_stay=("length_of_stay", "mean")).reset_index()
    st.dataframe(by_setting.round(2), hide_index=True, **STRETCH)

def render_returns(visits, filters):
    st.title("Revisit & Return Analysis")
    if empty_guard(visits): return
    rows = [(d, *analytics.return_rate(visits, d)) for d in (30, 90, 180)]
    kpi_row([(f"{d}-day return", f"{r:.1f}%" if r == r else "n/a", f"{n:,} eligible patient-days") for d, r, n in rows])
    by_year = analytics.return_rate_by_year(visits, 30)
    if len(by_year):
        fig = px.line(by_year, x="year", y="rate", markers=True, labels={"year": "Year", "rate": "30-day return rate (%)"}, title="30-day return rate by year (mature labels only)")
        fig.update_traces(line=dict(color=GOLD, width=2.4), marker=dict(size=8, color=PLUM)); show(fig)
    by_age = analytics.return_rate_by_age(visits, 30).dropna()
    if len(by_age):
        fig = px.bar(by_age, x="age_group", y="rate", labels={"age_group": "Age group", "rate": "30-day return rate (%)"}, title="30-day return rate by age group")
        fig.update_traces(marker_color=PLUM); show(fig, 320)
    st.caption("A return is a later observed visit day for an identified patient whose follow-up window has elapsed.")

def render_advanced(visits, filters):
    st.title("Advanced Exploration")
    if empty_guard(visits): return
    chapter = analytics.cost_by_chapter(visits)
    fig = px.treemap(chapter, path=["icd10_chapter"], values="total_claim", color="avg_claim",
                     color_continuous_scale=[[0, "#FBF7EF"], [0.45, "#C9A6C0"], [1, PLUM]], title="Total claim spend by ICD-10 chapter")
    fig.update_traces(textinfo="label+value"); show(fig, 440)
    cols = ["age", "total_claim", "length_of_stay", "total_visits", "visit_number", "days_since_prev_visit"]
    corr = analytics.correlation_matrix(visits, cols)
    fig = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale=[[0, PLUM], [0.5, "#FAF5ED"], [1, GOLD]], title="Spearman correlation between numeric measures")
    show(fig, 440)
