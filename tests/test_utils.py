"""Tests for utils module."""

import warnings

import matplotlib

matplotlib.use("Agg")

import pytest
import matplotlib.pyplot as plt
from pathlib import Path
import json
from lost_in_middle_tester.utils import (
    count_tokens,
    estimate_cost,
    generate_u_curve,
    save_results_json,
)


def test_count_tokens():
    """Test token counting."""
    text = "Hello world, this is a test."
    tokens = count_tokens(text)

    assert tokens > 0
    assert isinstance(tokens, int)


def test_estimate_cost():
    """Test cost estimation."""
    # Test GPT-4
    cost = estimate_cost("gpt-4", 100, 8000)
    assert cost > 0
    assert isinstance(cost, float)

    # Test GPT-3.5
    cost_35 = estimate_cost("gpt-3.5-turbo", 100, 8000)
    assert cost_35 < cost  # GPT-3.5 should be cheaper

    # Test unknown model (should use default)
    cost_unknown = estimate_cost("unknown-model", 100, 8000)
    assert cost_unknown > 0


def test_save_results_json(tmp_path):
    """Test JSON result saving."""
    results = {
        0.0: {
            "success_rate": 0.95,
            "success_count": 19,
            "total_count": 20
        },
        0.5: {
            "success_rate": 0.40,
            "success_count": 8,
            "total_count": 20
        }
    }

    output_path = tmp_path / "results.json"
    save_results_json(results, output_path)

    assert output_path.exists()

    with open(output_path, 'r', encoding='utf-8') as f:
        loaded = json.load(f)

    assert "0.0" in loaded or 0.0 in loaded
    assert "0.5" in loaded or 0.5 in loaded


def _sample_stats():
    return {
        0.0: {"success_rate": 1.0, "success_count": 2, "total_count": 2},
        0.5: {"success_rate": 0.4, "success_count": 1, "total_count": 2},
        1.0: {"success_rate": 0.9, "success_count": 2, "total_count": 3},
    }


def test_generate_u_curve_writes_png_without_missing_glyph_warnings(tmp_path):
    output_path = tmp_path / "u_curve.png"

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        generate_u_curve(_sample_stats(), output_path, "gpt-4")

    assert output_path.exists()
    assert output_path.stat().st_size > 0
    assert not [w for w in caught if "Glyph" in str(w.message)]


def test_generate_u_curve_uses_percent_positions(tmp_path, monkeypatch):
    original_close = plt.close
    monkeypatch.setattr(plt, "close", lambda *args, **kwargs: None)
    try:
        generate_u_curve(_sample_stats(), tmp_path / "u_curve.png", "gpt-4")
        axes = plt.gcf().axes[0]
        assert axes.get_xlabel() == "Passcode Position (%)"
        assert list(axes.lines[0].get_xdata()) == [0.0, 50.0, 100.0]
        assert "Lost-in-the-Middle Effect - gpt-4" in axes.get_title()
    finally:
        original_close("all")
