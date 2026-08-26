# Task Automation CLI Suite

A professional, industry-grade task automation CLI in Python with a modern terminal UI powered by [Rich](https://rich.readthedocs.io/).

## Install

```bash
pip install -e ".[dev]"
```

## Commands

### organize-files

Recursively organize files in a directory into category sub-folders based on file extensions.

```bash
# Organize files in a folder
task-auto organize-files /path/to/messy-folder

# Preview without moving anything
task-auto organize-files /path/to/messy-folder --dry-run

# Use a custom extension→category mapping
task-auto organize-files /path/to/messy-folder --config my_config.json
```

**Output:** A Rich table summarizing every file moved, its destination, and category. Collisions are handled automatically by appending `_1`, `_2`, etc.

### extract-emails

Extract unique email addresses from a single file or recursively from a folder.

```bash
# Extract from one file
task-auto extract-emails contacts.txt

# Extract from an entire folder
task-auto extract-emails /path/to/logs/

# Save sorted results to a file
task-auto extract-emails /path/to/docs/ -o emails.txt
```

**Output:** A styled Rich table listing all emails with a count. Optional file output is sorted and deduplicated.

### scrape-title

Fetch a web page and display its title and meta description.

```bash
# Scrape a single URL
task-auto scrape-title https://example.com

# Save results with a custom history log path
task-auto scrape-title https://example.com --history ./my_log.jsonl
```

**Output:** A Rich panel with the page title, description, and timestamp. Results are appended to a JSONL history log.

### Global flags

```bash
task-auto -v organize-files ...   # Enable debug logging
task-auto --help                  # Show all commands
```

## Key Concepts Demonstrated

| Concept | Where |
|---|---|
| `os`, `shutil` — filesystem traversal & file moving | `file_organizer.py` |
| `re` — robust regex email extraction | `email_extractor.py` |
| `requests` + `BeautifulSoup` — HTTP & HTML parsing | `web_scraper.py` |
| `json` — config loading & history serialization | `file_organizer.py`, `web_scraper.py` |
| `pathlib` — modern path handling throughout | All modules |
| `importlib.resources` — bundled config access | `file_organizer.py` |
| `click` — subcommand CLI framework | `cli.py` |
| `rich` — progress bars, tables, panels, colors | All modules |
| `logging` — internal debug/status tracking | All modules |
| `pytest` — unit tests with fixtures & mocks | `tests/` |

## Running Tests

```bash
pytest -v
```

## License

MIT
