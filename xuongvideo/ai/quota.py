"""Nhận biết lỗi hết lượt theo mẫu câu (sửa được trong config.toml)."""
from __future__ import annotations

MAU_BAN = ("overloaded", "529", "503", "timed out", "timeout", "temporarily unavailable", "connection reset")


def la_het_luot(thong_bao: str, mau: list[str]) -> bool:
    t = thong_bao.lower()
    if "overloaded" in t:  # máy chủ bận không phải hết lượt
        return False
    return any(m.lower() in t for m in mau)


def la_loi_tam_thoi(thong_bao: str) -> bool:
    t = thong_bao.lower()
    return any(m in t for m in MAU_BAN)
