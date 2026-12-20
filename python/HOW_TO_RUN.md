# Running the Carelytics dashboard

1. Put `anonymized_data.csv` next to `Carelytics_Complete_v5.ipynb` and run the notebook once (Run All). It writes `cleaning_outputs/cleaned_data.csv` and `observed_patient_days.csv`.
2. Keep `app.py`, the `carelytics/` folder and `carelytics-emblem.png` in the SAME folder as `cleaning_outputs/` (the notebook's folder, `python/`).
3. `pip install -r requirements.txt`, then `streamlit run app.py`.
