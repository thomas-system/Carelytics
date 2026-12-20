# Submission notes (read before handing in)

## 1. Placeholders that still need your real links
Replace these places once the Drive and GitHub links exist:
- `README.md`: the dataset link and the repository link (top of the file)
- `python/Carelytics_Complete_v5.ipynb`: Phase 1 cell (markdown table, "Project dataset link" and "Github link")
- `docs/Carelytics_Documentation.pdf`: page 2, Phase 1 table

## 2. Data in the repository
- `data/anonymized_data.zip`: the raw dataset, zipped (the same file is on Drive). Unzip it into `python/` before running the notebook.
- `data/final_carelytics_star/`: the 8 star-schema CSV files used by the Power BI file (`fact_visits.csv`, the `dim_*` tables and the `bridge_*` table).

## 3. Power BI file
`dashboard/Carelytics_Dashboard_Final.pbix` was refreshed from the final star schema (built from the final `cleaned_data.csv`) and its text boxes were updated to the new values. The untouched original is in `dashboard/original_backup/`.
The cards now match the notebook: 22.46% / 33.32% / 41.23% return rates, average claim 196.29, 232,780 patients, 359,179 visits. The total cost cards show 71M, which is 70.5M rounded; the text boxes say 70.5M.

Known differences (by design, not errors):
- Age bands: the .pbix uses under 18 / 18-30 / 31-50 / 51-70 / 71+, the notebook and PDF use 0-17 / 18-34 / 35-49 / 50-64 / 65+. The PDF says so next to the screenshots.
- Inpatient cost is 731K (it was 123K in the first run) because of the cleaning in the final notebook run, not because of an error in the star tables.

## 4. Documentation PDF
Section 4 uses the screenshots of the refreshed Power BI file (the same images are in `dashboard/images/powerbi/`) plus a new page for the Analytical Commentary. The "values differ" note was replaced by a note on the age bands and the 71M rounding. The project is classification only (Phase 1 no longer mentions regression or time series).

## 5. Notebook
`python/Carelytics_Complete_v5.ipynb` was run end to end (Restart and Run All) and saved, so the answers to Q1-Q8 and the charts are visible when it is opened. To rerun it, unzip `data/anonymized_data.zip` next to the notebook in `python/`.
Amounts are imputed during cleaning, so cost totals can change slightly from one run to the next; the return rates are stable.

## 6. HTML report
`dashboard/carelytics_dashboard.html` is the print-ready report written by Part 6 of the notebook. Its headline numbers were updated to the final run; the embedded chart images may still come from the first run. Rerun Part 6 to regenerate it completely.
