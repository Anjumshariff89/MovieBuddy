from pathlib import Path
import importlib
import openpyxl
import pytest


ROOT = Path(__file__).resolve().parent.parent


def test_project_structure_exists():
    for rel in [
        "src",
        "src/ingestion",
        "src/retrieval",
        "src/guardrails",
        "src/ui",
        "scripts",
        "tests",
        "chroma_db",
        "Data/movie_buddy_starter_3000.xlsx",
        "requirements.txt",
        ".env.example",
        ".gitignore",
    ]:
        assert (ROOT / rel).exists(), f"Missing expected path: {rel}"


def test_gitignore_hides_env():
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in gitignore
    assert ".venv/" in gitignore


def test_required_free_packages_importable():
    for mod in ["streamlit", "pandas", "openpyxl", "fastembed", "chromadb", "groq", "dotenv"]:
        assert importlib.import_module(mod) is not None


def test_no_pytorch_or_sentence_transformers():
    for forbidden in ["torch", "sentence_transformers"]:
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(forbidden)


def test_dataset_workbook_readable():
    wb = openpyxl.load_workbook(ROOT / "Data/movie_buddy_starter_3000.xlsx", read_only=True)
    assert set(["Titles", "Where to watch", "Data dictionary", "Sources and credits"]).issubset(
        set(wb.sheetnames)
    )
    wb.close()
