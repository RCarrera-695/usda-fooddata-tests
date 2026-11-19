"""Run every test offline by default: stub the LLM and the FDC call.

The live FDC protocol tests in test_fdc_search.py use requests directly and are
not affected by these variables.
"""
import pytest


@pytest.fixture(autouse=True)
def offline_mode(monkeypatch):
    monkeypatch.setenv("MC_LLM", "stub")
    monkeypatch.setenv("MC_FDC", "stub")
