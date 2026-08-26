"""Tests for web_scraper module."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests

from automation.web_scraper import scrape_page, append_to_history


_FAKE_HTML = """<!DOCTYPE html>
<html>
<head>
    <title>Test Page</title>
    <meta name="description" content="A test description for scraping.">
</head>
<body><p>Hello</p></body>
</html>"""

_FAKE_HTML_NO_DESC = """<!DOCTYPE html>
<html>
<head><title>No Desc Page</title></head>
<body></body>
</html>"""

_FAKE_HTML_OG_DESC = """<!DOCTYPE html>
<html>
<head>
    <title>OG Page</title>
    <meta property="og:description" content="OG fallback description.">
</head>
<body></body>
</html>"""


def _mock_response(text: str = _FAKE_HTML, status: int = 200, raise_for_status=None):
    resp = MagicMock()
    resp.text = text
    resp.status_code = status
    resp.raise_for_status.side_effect = raise_for_status
    return resp


class TestScrapePage:
    @patch("automation.web_scraper.requests.get")
    def test_basic_scrape(self, mock_get):
        mock_get.return_value = _mock_response()
        result = scrape_page("https://example.com")
        assert result["title"] == "Test Page"
        assert result["description"] == "A test description for scraping."
        assert result["url"] == "https://example.com"
        assert "fetched_at" in result

    @patch("automation.web_scraper.requests.get")
    def test_no_description_fallback(self, mock_get):
        mock_get.return_value = _mock_response(_FAKE_HTML_NO_DESC)
        result = scrape_page("https://example.com")
        assert result["title"] == "No Desc Page"
        assert result["description"] == "(no description)"

    @patch("automation.web_scraper.requests.get")
    def test_og_description_fallback(self, mock_get):
        mock_get.return_value = _mock_response(_FAKE_HTML_OG_DESC)
        result = scrape_page("https://example.com")
        assert result["description"] == "OG fallback description."

    @patch("automation.web_scraper.requests.get")
    def test_connection_error(self, mock_get):
        mock_get.side_effect = requests.ConnectionError("refused")
        with pytest.raises(requests.ConnectionError, match="Connection error"):
            scrape_page("https://bad.host")

    @patch("automation.web_scraper.requests.get")
    def test_timeout_error(self, mock_get):
        mock_get.side_effect = requests.Timeout("timed out")
        with pytest.raises(requests.Timeout, match="timed out"):
            scrape_page("https://slow.site")

    @patch("automation.web_scraper.requests.get")
    def test_http_error(self, mock_get):
        resp = _mock_response(status=404, raise_for_status=requests.HTTPError("404"))
        mock_get.return_value = resp
        with pytest.raises(requests.RequestException):
            scrape_page("https://example.com/missing")

    @patch("automation.web_scraper.requests.get")
    def test_no_title_tag(self, mock_get):
        mock_get.return_value = _mock_response("<html><body>No title</body></html>")
        result = scrape_page("https://example.com")
        assert result["title"] == "(no title)"

    @patch("automation.web_scraper.requests.get")
    def test_timeout_param_forwarded(self, mock_get):
        mock_get.return_value = _mock_response()
        scrape_page("https://example.com", timeout=5)
        _, kwargs = mock_get.call_args
        assert kwargs["timeout"] == 5


class TestAppendHistory:
    def test_append_creates_file(self, tmp_path):
        path = tmp_path / "history.jsonl"
        result = {"url": "https://x.com", "title": "X", "description": "d", "fetched_at": "now"}
        append_to_history(result, path)
        assert path.exists()
        lines = path.read_text().strip().split("\n")
        assert len(lines) == 1
        data = json.loads(lines[0])
        assert data["title"] == "X"

    def test_append_multiple(self, tmp_path):
        path = tmp_path / "log.jsonl"
        for i in range(3):
            append_to_history({"url": f"https://{i}.com", "title": str(i), "description": "", "fetched_at": ""}, path)
        lines = path.read_text().strip().split("\n")
        assert len(lines) == 3
