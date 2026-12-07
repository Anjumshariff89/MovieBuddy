"""Phase 1: Load and clean Movie Buddy Excel dataset into Data/processed/."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_EXCEL_PATH = ROOT_DIR / "Data" / "movie_buddy_starter_3000.xlsx"
DEFAULT_OUTPUT_DIR = ROOT_DIR / "Data" / "processed"

INT_COLUMNS = ["release_year", "seasons", "episodes", "vote_count"]
FLOAT_COLUMNS = ["runtime_min", "binge_hours", "rating", "popularity"]
BOOL_COLUMNS = ["free_to_watch", "has_plot"]


def _to_bool(series: pd.Series) -> pd.Series:
    """Normalize 0/1, TRUE/FALSE, bool values into strict booleans."""
    def _parse(val: Any) -> bool:
        if pd.isna(val):
            return False
        if isinstance(val, bool):
            return val
        if isinstance(val, (int, float)):
            return bool(int(val))
        return str(val).strip().lower() in {"1", "true", "yes"}

    return series.apply(_parse).astype(bool)


def _strip_string_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip leading/trailing whitespace from all object/string columns."""
    out = df.copy()
    for col in out.select_dtypes(include=["object", "string"]).columns:
        out[col] = out[col].apply(lambda v: v.strip() if isinstance(v, str) else v)
    return out


def load_all_sheets(excel_path: Path = DEFAULT_EXCEL_PATH) -> dict[str, pd.DataFrame]:
    """Load all 4 sheets from movie_buddy_starter_3000.xlsx."""
    sheets = pd.read_excel(
        excel_path,
        sheet_name=["Titles", "Where to watch", "Data dictionary", "Sources and credits"],
        engine="openpyxl",
    )
    return sheets


def clean_titles(df: pd.DataFrame) -> pd.DataFrame:
    """Clean Titles sheet according to the Data dictionary rules."""
    out = _strip_string_columns(df)
    out = out.dropna(how="all")

    # Empty certification_in must be treated as 'Unknown', never as safe or unsafe
    cert = out["certification_in"].fillna("").astype(str).str.strip()
    out["certification_in"] = cert.replace("", "Unknown")

    for col in BOOL_COLUMNS:
        if col in out.columns:
            out[col] = _to_bool(out[col])

    for col in INT_COLUMNS:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")

    for col in FLOAT_COLUMNS:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype(float)

    if "data_as_of" in out.columns:
        out["data_as_of"] = pd.to_datetime(out["data_as_of"], errors="coerce").dt.strftime("%Y-%m-%d")

    out = out.drop_duplicates(subset=["title_id"], keep="first").reset_index(drop=True)
    return out


def clean_where_to_watch(df: pd.DataFrame) -> pd.DataFrame:
    """Clean Where to watch sheet: India region, platform_group, access_type, as_of."""
    out = _strip_string_columns(df)
    out = out.dropna(how="all")

    if "region" in out.columns:
        out = out[out["region"].astype(str).str.upper() == "IN"].copy()

    if "as_of" in out.columns:
        out["as_of"] = pd.to_datetime(out["as_of"], errors="coerce").dt.strftime("%Y-%m-%d")

    # Fallback if platform_group is empty: copy platform
    pg = out["platform_group"].fillna("").astype(str).str.strip()
    plat = out["platform"].fillna("").astype(str).str.strip()
    out["platform_group"] = pg.where(pg != "", plat)

    out = out.drop_duplicates(
        subset=["title_id", "platform_group", "access_type", "region"],
        keep="first",
    ).reset_index(drop=True)
    return out


def build_lookup(titles_df: pd.DataFrame, wtw_df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Join cleaned Titles and Where to watch by title_id into a fast lookup dict."""
    wtw_grouped: dict[str, list[dict[str, str]]] = {}
    for row in wtw_df.to_dict(orient="records"):
        tid = str(row["title_id"])
        wtw_grouped.setdefault(tid, []).append(
            {
                "platform_group": str(row.get("platform_group", "")),
                "access_type": str(row.get("access_type", "")),
                "region": str(row.get("region", "IN")),
                "as_of": str(row.get("as_of", "")),
            }
        )

    lookup: dict[str, dict[str, Any]] = {}
    for row in titles_df.to_dict(orient="records"):
        clean_row: dict[str, Any] = {}
        for k, v in row.items():
            if pd.isna(v):
                clean_row[k] = None
            elif hasattr(v, "item"):
                clean_row[k] = v.item()
            else:
                clean_row[k] = v
        tid = str(clean_row["title_id"])
        options = wtw_grouped.get(tid, [])
        clean_row["streaming_options"] = options
        clean_row["platform_groups"] = sorted({o["platform_group"] for o in options if o["platform_group"]})
        lookup[tid] = clean_row

    return lookup


def run_phase1(
    excel_path: Path = DEFAULT_EXCEL_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Any]:
    """Execute Phase 1 end-to-end and save cleaned artifacts to Data/processed/."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sheets = load_all_sheets(excel_path)

    titles_clean = clean_titles(sheets["Titles"])
    wtw_clean = clean_where_to_watch(sheets["Where to watch"])
    data_dict = _strip_string_columns(sheets["Data dictionary"].dropna(how="all")).reset_index(drop=True)
    sources = _strip_string_columns(sheets["Sources and credits"].dropna(how="all")).reset_index(drop=True)

    titles_clean.to_csv(output_dir / "titles_clean.csv", index=False)
    wtw_clean.to_csv(output_dir / "where_to_watch_clean.csv", index=False)
    data_dict.to_csv(output_dir / "data_dictionary.csv", index=False)
    sources.to_csv(output_dir / "sources_and_credits.csv", index=False)

    lookup = build_lookup(titles_clean, wtw_clean)
    (output_dir / "lookup.json").write_text(
        json.dumps(lookup, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "titles_count": len(titles_clean),
        "where_to_watch_count": len(wtw_clean),
        "data_dictionary_count": len(data_dict),
        "sources_count": len(sources),
        "lookup_count": len(lookup),
        "titles_df": titles_clean,
        "wtw_df": wtw_clean,
    }


if __name__ == "__main__":
    result = run_phase1()
    print(
        f"Processed counts -> Titles: {result['titles_count']}, "
        f"Where to watch: {result['where_to_watch_count']}, "
        f"Data dictionary: {result['data_dictionary_count']}, "
        f"Sources: {result['sources_count']}, "
        f"Lookup entries: {result['lookup_count']}"
    )
    cols = ["title_id", "type", "title", "language", "release_year", "certification_in", "free_to_watch", "streaming_in"]
    print("\nSample Titles (5 rows):")
    print(result["titles_df"][cols].head(5).to_string(index=False))
    print("\nSample Where to watch (5 rows):")
    print(result["wtw_df"].head(5).to_string(index=False))
