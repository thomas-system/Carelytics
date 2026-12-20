"""Notebook palette for Streamlit: plum, cream, blush and lime."""
import streamlit as st

CSS = """
<style>
.block-container {padding-top: 1.6rem; max-width: 1280px;}
h1, h2, h3 {font-family: Georgia, serif; color: #4A2548; font-weight: 500;}
section[data-testid="stSidebar"] {background: #F2E6D7;}
.cl-kpi {background:#F2E6D7;border:1px solid #DAC9CF;border-top:3px solid #D9EF57;border-radius:6px;padding:14px 16px;}
.cl-kpi .l {font:10px Arial;letter-spacing:2px;text-transform:uppercase;color:#896B86;}
.cl-kpi .v {font:26px/1.3 Georgia,serif;color:#4A2548;}
.cl-kpi .n {font:12px Arial;color:#725B6E;}
.cl-note {font:12px/1.6 Arial;color:#725B6E;margin:4px 2px 14px;}
</style>
"""

def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
