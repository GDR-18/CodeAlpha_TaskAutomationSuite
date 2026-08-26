"""Tests for email_extractor module."""

import pytest
from pathlib import Path

from automation.email_extractor import (
    extract_emails_from_text,
    extract_emails_from_file,
    extract_emails_from_folder,
    sorted_email_list,
    build_email_table,
)


class TestExtractFromText:
    def test_simple_email(self):
        result = extract_emails_from_text("Contact me at user@example.com")
        assert "user@example.com" in result

    def test_multiple_emails(self):
        text = "a@b.com and c@d.org and e@f.net"
        result = extract_emails_from_text(text)
        assert len(result) == 3

    def test_deduplication(self):
        text = "a@b.com, a@b.com, A@B.COM"
        result = extract_emails_from_text(text)
        assert len(result) == 1

    def test_plus_addressing(self):
        text = "user+tag@gmail.com"
        result = extract_emails_from_text(text)
        assert "user+tag@gmail.com" in result

    def test_subdomains(self):
        text = "admin@mail.server.example.co.uk"
        result = extract_emails_from_text(text)
        assert "admin@mail.server.example.co.uk" in result

    def test_no_emails(self):
        result = extract_emails_from_text("no emails here at all")
        assert len(result) == 0

    def test_special_chars_in_local(self):
        text = "user.name-test_foo@domain.com"
        result = extract_emails_from_text(text)
        assert "user.name-test_foo@domain.com" in result

    def test_period_in_local(self):
        text = "john.doe@company.com"
        result = extract_emails_from_text(text)
        assert "john.doe@company.com" in result


class TestExtractFromFile:
    def test_file_extraction(self, tmp_path):
        f = tmp_path / "contacts.txt"
        f.write_text("Email: test@example.com\nAlso: foo@bar.org")
        result = extract_emails_from_file(f)
        assert "test@example.com" in result
        assert "foo@bar.org" in result

    def test_missing_file_raises(self):
        with pytest.raises(FileNotFoundError):
            extract_emails_from_file(Path("/nonexistent/file.txt"))


class TestExtractFromFolder:
    def test_folder_scan(self, tmp_path):
        (tmp_path / "a.txt").write_text("a@b.com")
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "b.txt").write_text("c@d.org")
        result = extract_emails_from_folder(tmp_path)
        assert "a@b.com" in result
        assert "c@d.org" in result

    def test_non_text_files_skipped(self, tmp_path):
        (tmp_path / "image.bin").write_bytes(b"\xff\xd8")
        result = extract_emails_from_folder(tmp_path)
        assert len(result) == 0

    def test_not_a_directory_raises(self):
        with pytest.raises(NotADirectoryError):
            extract_emails_from_folder(Path("/nope"))


class TestSortedList:
    def test_sorting(self):
        emails = {"z@y.com", "a@b.com", "m@n.com"}
        result = sorted_email_list(emails)
        assert result == ["a@b.com", "m@n.com", "z@y.com"]


class TestBuildTable:
    def test_table_builds(self):
        emails = {"a@b.com", "c@d.org"}
        table = build_email_table(emails)
        assert table.row_count == 3  # 2 emails + count row
