"""Carelytics healthcare analytics dashboard (Streamlit entry point).

Run with:
    streamlit run app.py

This dashboard is intentionally limited to healthcare data analysis. Machine
learning evaluation is reported in Part 5B of `Carelytics_Complete_v5.ipynb`,
which scores the models trained in Parts 4 and 5.
"""

from __future__ import annotations

import streamlit as st

from carelytics.config import EMBLEM_PATH
from carelytics.dashboard.components import (
    apply_filters,
    footer,
    get_bundle,
    sidebar_controls,
)
from carelytics.dashboard.pages import (
    render_advanced,
    render_diagnosis,
    render_overview,
    render_patients,
    render_returns,
    render_utilization,
)
from carelytics.dashboard.theme import inject_css

RENDERERS = {
    "Healthcare Overview": render_overview,
    "Patient Analysis": render_patients,
    "Diagnosis Analysis": render_diagnosis,
    "Hospital Utilization": render_utilization,
    "Revisit & Return Analysis": render_returns,
    "Advanced Exploration": render_advanced,
}


def main() -> None:
    st.set_page_config(
        page_title="Carelytics | Healthcare Analytics",
        page_icon=str(EMBLEM_PATH) if EMBLEM_PATH.exists() else "🩺",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_css()

    try:
        bundle = get_bundle()
    except FileNotFoundError as error:
        st.error(str(error))
        st.info(
            "Open and run `Carelytics_Complete_v5.ipynb` once. The notebook writes "
            "`cleaning_outputs/cleaned_data.csv`, which this dashboard reads."
        )
        st.stop()
        return

    page, filters = sidebar_controls(bundle)
    visits = apply_filters(bundle["visits"], filters)

    renderer = RENDERERS.get(page, render_overview)
    renderer(visits, filters)
    footer()


if __name__ == "__main__":
    main()
