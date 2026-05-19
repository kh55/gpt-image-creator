import json
import os
import secrets
from datetime import datetime
from pathlib import Path


def gallery_path(output_dir):
    return Path(output_dir) / "gallery.json"


def read_gallery(output_dir):
    """保存済みエントリを保存順のリストで返す。欠損・破損・非リストは []。"""
    path = gallery_path(output_dir)
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError):
        return []
    if not isinstance(data, list):
        return []
    return data


def list_gallery(output_dir):
    """追加逆順（新しい順）でエントリを返す。"""
    entries = read_gallery(output_dir)
    # append_entry は常に末尾追記のため、reversed が時系列の新しい順と等価
    return list(reversed(entries))


def append_entry(output_dir, entry):
    """エントリを追記し、一時ファイル + os.replace で原子的に永続化する。"""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    entries = read_gallery(out)
    entries.append(entry)
    path = gallery_path(out)
    tmp = path.parent / (path.name + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def new_id(now=None):
    """20260519-153012-ab12 形式（辞書順=時系列 + ランダム接尾辞）の ID を返す。"""
    now = now or datetime.now().astimezone()
    return now.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)
