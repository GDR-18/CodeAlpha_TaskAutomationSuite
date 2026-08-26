"""Tests for CLI entry points via Click.testing.CliRunner."""

import json
from pathlib import Path

from click.testing import CliRunner

from automation.cli import main


def test_organize_files_help():
    runner = CliRunner()
    result = runner.invoke(main, ["organize-files", "--help"])
    assert result.exit_code == 0
    assert "Organize files" in result.output


def test_extract_emails_help():
    runner = CliRunner()
    result = runner.invoke(main, ["extract-emails", "--help"])
    assert result.exit_code == 0
    assert "Extract" in result.output


def test_scrape_title_help():
    runner = CliRunner()
    result = runner.invoke(main, ["scrape-title", "--help"])
    assert result.exit_code == 0
    assert "Fetch a URL" in result.output


def test_organize_files_dry_run(tmp_path):
    (tmp_path / "photo.jpg").write_bytes(b"\xff\xd8")
    runner = CliRunner()
    result = runner.invoke(main, ["organize-files", str(tmp_path), "--dry-run"])
    assert result.exit_code == 0
    assert "DRY RUN" in result.output
    assert not (tmp_path / "Images").exists()


def test_extract_emails_file(tmp_path):
    f = tmp_path / "emails.txt"
    f.write_text("Reach me at hello@test.com or support@test.org")
    runner = CliRunner()
    result = runner.invoke(main, ["extract-emails", str(f)])
    assert result.exit_code == 0
    assert "hello@test.com" in result.output
    assert "support@test.org" in result.output


def test_extract_emails_output_file(tmp_path):
    f = tmp_path / "data.txt"
    f.write_text("a@b.com")
    out = tmp_path / "result.txt"
    runner = CliRunner()
    result = runner.invoke(main, ["extract-emails", str(f), "-o", str(out)])
    assert result.exit_code == 0
    assert out.exists()
    assert "a@b.com" in out.read_text()


def test_scrape_title_bad_host():
    runner = CliRunner()
    result = runner.invoke(main, ["scrape-title", "https://this-host-does-not-exist-xyz123.invalid"])
    assert result.exit_code != 0
    assert "Scrape failed" in result.output or "Error" in result.output
