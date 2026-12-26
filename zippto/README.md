# Zippto Night Owl

**Verdict:** end free night delivery, close nights in Gurugram and Hyderabad, trial Bengaluru and Mumbai with a stop rule. See `CFO_MEMO.pdf` and `REPORT.pdf`.

| File | Content |
|---|---|
| `sql/clean.sql`, `sql/questions.sql` | Cleaning, margin model, 12 queries |
| `ANSWERS.md` | Answer table |
| `experiment.py`, `experiment_results.txt` | Experiment, novelty, bonus analyses |
| `app.py` | Streamlit dashboard |

## Run
Put the dataset CSVs and `cost_sheet.json` in `data/`, then:

    pip install -r requirements.txt
    python run.py && python experiment.py && python report.py
    streamlit run app.py
