"""Tests for file_organizer module."""

import json
import pytest
from pathlib import Path

from automation.file_organizer import (
    load_config,
    _invert_config,
    _collision_safe_dest,
    organize,
    MoveRecord,
    OrganizeResult,
)


class TestLoadConfig:
    def test_load_default_config(self):
        config = load_config()
        assert isinstance(config, dict)
        assert "Images" in config
        assert ".jpg" in config["Images"]

    def test_load_custom_config(self, tmp_path):
        custom = {"Custom": [".foo", ".bar"]}
        cfg_path = tmp_path / "custom.json"
        cfg_path.write_text(json.dumps(custom), encoding="utf-8")
        config = load_config(cfg_path)
        assert config == custom

    def test_load_missing_config_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_config(tmp_path / "nonexistent.json")


class TestInvertConfig:
    def test_inversion(self):
        config = {"Docs": [".pdf", ".docx"], "Images": [".png"]}
        inv = _invert_config(config)
        assert inv[".pdf"] == "Docs"
        assert inv[".docx"] == "Docs"
        assert inv[".png"] == "Images"

    def test_extension_normalization(self):
        config = {"X": [".PNG", ".Jpg"]}
        inv = _invert_config(config)
        assert inv[".png"] == "X"
        assert inv[".jpg"] == "X"


class TestCollisionSafeDest:
    def test_no_collision(self, tmp_path):
        dest = _collision_safe_dest(tmp_path, "file.txt")
        assert dest.name == "file.txt"

    def test_collision_rename(self, tmp_path):
        (tmp_path / "file.txt").write_text("first")
        dest = _collision_safe_dest(tmp_path, "file.txt")
        assert dest.name == "file_1.txt"

    def test_multiple_collisions(self, tmp_path):
        (tmp_path / "file.txt").write_text("a")
        (tmp_path / "file_1.txt").write_text("b")
        dest = _collision_safe_dest(tmp_path, "file.txt")
        assert dest.name == "file_2.txt"


class TestOrganize:
    def test_basic_organize(self, tmp_path):
        (tmp_path / "photo.jpg").write_bytes(b"\xff\xd8")
        (tmp_path / "notes.txt").write_text("hello")
        (tmp_path / "data.json").write_text("{}")

        result = organize(tmp_path)
        assert len(result.moved) == 3
        assert (tmp_path / "Images" / "photo.jpg").exists()
        assert (tmp_path / "Documents" / "notes.txt").exists()
        assert (tmp_path / "Data" / "data.json").exists()

    def test_dry_run_does_not_move(self, tmp_path):
        (tmp_path / "pic.png").write_bytes(b"\x89PNG")
        result = organize(tmp_path, dry_run=True)
        assert len(result.moved) == 1
        assert not (tmp_path / "Images").exists()

    def test_collision_safe_organize(self, tmp_path):
        cat_dir = tmp_path / "Images"
        cat_dir.mkdir()
        (cat_dir / "photo.jpg").write_text("existing")
        (tmp_path / "photo.jpg").write_text("new")

        result = organize(tmp_path)
        assert len(result.moved) == 1
        assert result.moved[0].dest.name == "photo_1.jpg"
        assert (tmp_path / "Images" / "photo_1.jpg").exists()

    def test_other_category(self, tmp_path):
        (tmp_path / "mystery.xyz").write_text("x")
        result = organize(tmp_path)
        assert len(result.moved) == 1
        assert result.moved[0].category == "Other"
        assert (tmp_path / "Other" / "mystery.xyz").exists()

    def test_not_a_directory_raises(self):
        with pytest.raises(NotADirectoryError):
            organize(Path("/nonexistent/path"))

    def test_subdirectories_scanned(self, tmp_path):
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "pic.bmp").write_bytes(b"BM")
        result = organize(tmp_path)
        assert len(result.moved) == 1
        assert (tmp_path / "Images" / "pic.bmp").exists()
