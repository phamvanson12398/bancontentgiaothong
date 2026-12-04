"""Chạy một lệnh CLI của AI, phân loại lỗi: hết lượt / tạm thời / khác."""
from __future__ import annotations

import shutil
import subprocess

from .base import HetLuot, LoiAI, LoiTamThoi
from .quota import la_het_luot, la_loi_tam_thoi


def tim_lenh(ten: str) -> str:
    # Trên Windows, lệnh cài bằng npm là file .cmd; shutil.which tìm được cả .cmd/.exe.
    duong_dan = shutil.which(ten)
    if not duong_dan:
        raise LoiAI(f"Không tìm thấy lệnh '{ten}'. Đã cài và mở lại cửa sổ lệnh chưa?")
    return duong_dan


def chay(lenh: list[str], dau_vao: str | None, cwd, thoi_gian: int, mau_het_luot: list[str]) -> str:
    try:
        p = subprocess.run(
            lenh, input=dau_vao, cwd=cwd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=thoi_gian,
        )
    except subprocess.TimeoutExpired as e:
        raise LoiTamThoi(f"Quá {thoi_gian} giây chưa trả lời") from e
    ra = (p.stdout or "") + "\n" + (p.stderr or "")
    if p.returncode != 0:
        if la_het_luot(ra, mau_het_luot):
            raise HetLuot(ra.strip()[-500:])
        if la_loi_tam_thoi(ra):
            raise LoiTamThoi(ra.strip()[-500:])
        raise LoiAI(ra.strip()[-500:])
    return p.stdout
