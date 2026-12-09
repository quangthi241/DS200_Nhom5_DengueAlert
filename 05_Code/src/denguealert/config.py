"""Đọc cấu hình YAML, thay ${DENGUE_DATA}, trả về dict + các đường dẫn tiện dụng."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

CODE_ROOT = Path(__file__).resolve().parents[2]          # .../05_Code
DEFAULT_CONFIG = CODE_ROOT / "configs" / "default.yaml"


def data_dir() -> Path:
    return Path(os.environ.get("DENGUE_DATA", Path.home() / "dengue_data")).expanduser()


def _expand(obj: Any) -> Any:
    if isinstance(obj, str):
        obj = obj.replace("${DENGUE_DATA}", str(data_dir()))
        return re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), m.group(0)), obj)
    if isinstance(obj, dict):
        return {k: _expand(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_expand(v) for v in obj]
    return obj


def load_config(path: str | os.PathLike | None = None) -> dict:
    with open(path or DEFAULT_CONFIG, encoding="utf-8") as f:
        cfg = _expand(yaml.safe_load(f))
    rd = Path(cfg["paths"]["report_dir"])
    cfg["paths"]["report_dir"] = str(rd if rd.is_absolute() else (CODE_ROOT / rd).resolve())
    return cfg


def path(cfg: dict, key: str, *parts: str, mkdir: bool = False) -> Path:
    """path(cfg, "processed", "labels.parquet") -> Path; mkdir=True tạo thư mục cha."""
    p = Path(cfg["paths"][key]).joinpath(*parts)
    if mkdir:
        (p if not p.suffix else p.parent).mkdir(parents=True, exist_ok=True)
    return p


def split_of_year(year: int, splits: dict) -> str | None:
    """Trả về 'train'/'val'/'test' cho năm của miền đích, None nếu nằm ngoài."""
    for name in ("train", "val", "test"):
        lo, hi = splits[name]
        if lo <= year <= hi:
            return name
    return None


def source_split_of_year(year: int, cfg: dict) -> str | None:
    """Nguồn (spec §5): val = 2005–2006; train = ≤2004 và ≥2011; các năm test của đích
    (2007–2010) bị loại khỏi nguồn để không lộ điều kiện toàn cầu của giai đoạn test."""
    lo, hi = cfg["splits"]["source"]["val"]
    if lo <= year <= hi:
        return "val"
    tlo, thi = cfg["splits"]["target"]["test"]
    if tlo <= year <= thi:
        return None
    return "train"
