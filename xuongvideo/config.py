"""Đọc config.toml, điền giá trị mặc định từ config.example.toml."""
from __future__ import annotations

import tomllib
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent


def _tron(mac_dinh: dict, rieng: dict) -> dict:
    kq = dict(mac_dinh)
    for k, v in rieng.items():
        kq[k] = _tron(kq[k], v) if isinstance(v, dict) and isinstance(kq.get(k), dict) else v
    return kq


def tai_cau_hinh(duong_dan: str | Path | None = None) -> dict:
    with open(GOC / "config.example.toml", "rb") as f:
        cfg = tomllib.load(f)
    p = Path(duong_dan) if duong_dan else GOC / "config.toml"
    if p.exists():
        with open(p, "rb") as f:
            cfg = _tron(cfg, tomllib.load(f))
    du_lieu = Path(cfg["chung"]["thu_muc_du_lieu"])
    if not du_lieu.is_absolute():
        du_lieu = GOC / du_lieu
    cfg["chung"]["thu_muc_du_lieu"] = du_lieu
    return cfg
