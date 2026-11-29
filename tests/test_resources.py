import sys

from student_report_generator import resources


def test_icon_missing_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert resources.icon_path() is None


def test_icon_found_in_bundle(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.ico").write_bytes(b"\x00\x00\x01\x00")
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert resources.icon_path() == tmp_path / "assets" / "app.ico"


def test_source_checkout_points_at_repo_root():
    assert (resources.base_dir() / "pyproject.toml").is_file()
