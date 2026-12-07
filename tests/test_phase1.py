import json
from pathlib import Path
import pandas as pd

from src.ingestion.loader import DEFAULT_OUTPUT_DIR, run_phase1


ROOT = Path(__file__).resolve().parent.parent


def test_phase1_outputs_and_cleaning():
    summary = run_phase1(output_dir=DEFAULT_OUTPUT_DIR)

    assert summary["titles_count"] == 3000
    assert summary["where_to_watch_count"] == 8742
    assert summary["lookup_count"] == 3000

    titles = pd.read_csv(DEFAULT_OUTPUT_DIR / "titles_clean.csv", keep_default_na=False)
    assert len(titles) == 3000
    # EC-01: Empty certification_in mapped to Unknown
    assert "" not in set(titles["certification_in"])
    assert "Unknown" in set(titles["certification_in"])
    # EC-02: No trailing/leading whitespace in certification_in
    assert all(val == val.strip() for val in titles["certification_in"])

    wtw = pd.read_csv(DEFAULT_OUTPUT_DIR / "where_to_watch_clean.csv", keep_default_na=False)
    assert len(wtw) == 8742
    assert set(wtw["region"]) == {"IN"}

    lookup = json.loads((DEFAULT_OUTPUT_DIR / "lookup.json").read_text(encoding="utf-8"))
    assert len(lookup) == 3000
    # EC-04: Chamatkar retains multiple streaming options
    assert "m_45002" in lookup
    assert len(lookup["m_45002"]["streaming_options"]) >= 4
