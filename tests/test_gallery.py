import re
from pathlib import Path

import gallery


def test_read_missing_returns_empty(tmp_path):
    assert gallery.read_gallery(tmp_path) == []


def test_read_corrupted_returns_empty(tmp_path):
    (tmp_path / "gallery.json").write_text("{ not json", encoding="utf-8")
    assert gallery.read_gallery(tmp_path) == []


def test_read_non_list_returns_empty(tmp_path):
    (tmp_path / "gallery.json").write_text('{"a": 1}', encoding="utf-8")
    assert gallery.read_gallery(tmp_path) == []


def test_append_creates_dir_and_file(tmp_path):
    target = tmp_path / "out"
    gallery.append_entry(target, {"id": "20260519-000001-aaaa"})
    assert (target / "gallery.json").exists()
    assert gallery.read_gallery(target) == [{"id": "20260519-000001-aaaa"}]


def test_append_roundtrip_multiple(tmp_path):
    gallery.append_entry(tmp_path, {"id": "20260519-000001-aaaa"})
    gallery.append_entry(tmp_path, {"id": "20260519-000002-bbbb"})
    ids = [e["id"] for e in gallery.read_gallery(tmp_path)]
    assert ids == ["20260519-000001-aaaa", "20260519-000002-bbbb"]


def test_list_gallery_newest_first(tmp_path):
    gallery.append_entry(tmp_path, {"id": "20260519-000001-aaaa"})
    gallery.append_entry(tmp_path, {"id": "20260520-120000-bbbb"})
    ids = [e["id"] for e in gallery.list_gallery(tmp_path)]
    assert ids == ["20260520-120000-bbbb", "20260519-000001-aaaa"]


def test_append_leaves_no_tmp_file(tmp_path):
    gallery.append_entry(tmp_path, {"id": "20260519-000001-aaaa"})
    leftovers = list(Path(tmp_path).glob("*.tmp"))
    assert leftovers == []


def test_new_id_format_and_unique():
    a = gallery.new_id()
    b = gallery.new_id()
    assert re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{4}", a)
    assert a != b


def test_read_invalid_utf8_returns_empty(tmp_path):
    (tmp_path / "gallery.json").write_bytes(b"\xff\xfe invalid")
    assert gallery.read_gallery(tmp_path) == []
