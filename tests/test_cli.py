"""CLI tests (mocked API client, no network)."""

import json
import re

import pytest
from typer.testing import CliRunner

from lost_in_middle_tester.cli import app


runner = CliRunner()


class FakeClient:
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model

    def query(self, prompt: str) -> str:
        match = re.search(r"SECRET_CODE_(?!XXXX)[A-Z0-9]{4}", prompt)
        return match.group(0) if match else ""


def test_dry_run_does_not_require_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    result = runner.invoke(app, ["--dry-run"])

    assert result.exit_code == 0, result.output
    assert "Dry-run" in result.output


def test_real_run_still_requires_api_key(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    result = runner.invoke(app, ["--output-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "未提供 API 密钥" in result.output


def test_unknown_provider_is_rejected():
    result = runner.invoke(app, ["--provider", "openaii", "--dry-run"])
    assert result.exit_code == 2
    assert "provider" in result.output


@pytest.mark.parametrize(
    "args",
    [
        ["--num-positions", "1"],
        ["--num-positions", "0"],
        ["--num-tests", "0"],
        ["--text-length", "0"],
    ],
)
def test_invalid_numeric_limits_are_rejected(args):
    result = runner.invoke(app, [*args, "--dry-run"])
    assert result.exit_code == 2, result.output


@pytest.mark.parametrize(
    ("flag", "expect_plot"),
    [("--show-plot", True), ("--no-show-plot", False)],
)
def test_show_plot_controls_chart(tmp_path, monkeypatch, flag, expect_plot):
    monkeypatch.setattr("lost_in_middle_tester.cli.OpenAIClient", FakeClient)

    result = runner.invoke(
        app,
        [
            "--api-key",
            "test-key",
            "--model",
            "gpt-4",
            "--num-positions",
            "2",
            "--num-tests",
            "1",
            "--text-length",
            "50",
            "--output-dir",
            str(tmp_path),
            flag,
        ],
    )

    assert result.exit_code == 0, result.output
    json_files = list(tmp_path.glob("results_*.json"))
    plot_files = list(tmp_path.glob("u_curve_*.png"))
    assert len(json_files) == 1
    assert bool(plot_files) is expect_plot

    with open(json_files[0], encoding="utf-8") as handle:
        saved = json.load(handle)
    assert len(saved) == 2
