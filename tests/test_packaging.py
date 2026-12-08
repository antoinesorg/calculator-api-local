"""Packaging checks documenting known quirks."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_pyproject_does_not_depend_on_calculator_cli() -> None:
    """Known quirk: README says the API reuses `calculator-cli`, but no such package exists.

    core.py is self-contained and pyproject.toml has no such dependency. This pins that
    current state (README is intentionally not changed in this milestone).
    """
    assert "calculator-cli" not in (ROOT / "pyproject.toml").read_text()
    assert "calculator-cli" in (ROOT / "README.md").read_text()
