"""Gắn nhãn rủi ro và lọc sơ bộ, không cần AI."""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone

HANGUL = re.compile(r"[가-힣]")


def gan_nhan(cfg: dict, tieu_de: str, mo_ta: str, nguoi_dang: str, quoc_gia: str | None = None) -> tuple[str, str]:
    """Trả (nhãn, lý do). Đỏ = loại; cam = có chủ bản quyền (vẫn dùng); vàng = người thường."""
    n = cfg["nhan"]
    chu = f"{tieu_de}\n{mo_ta}\n{nguoi_dang}".lower()
    if (quoc_gia or "").upper() == "KR" or HANGUL.search(f"{tieu_de} {nguoi_dang}"):
        return "do", "Clip từ kênh Hàn"
    for tu in n["tu_loai"]:
        if re.search(rf"\b{re.escape(tu.lower())}\b", chu):
            return "do", f"Có từ '{tu}'"
    for ten in n["chu_ban_quyen"]:
        if ten.lower() in chu:
            return "cam", f"Có chủ bản quyền: {ten}"
    return "vang", ""


def qua_loc_do_dai(cfg: dict, do_dai: float | None) -> bool:
    if do_dai is None:
        return True  # chưa biết thì để bước sau kiểm tra
    g = cfg["nguon"]
    return g["do_dai_toi_thieu"] <= do_dai <= g["do_dai_toi_da"]


def diem_so_bo(luot_xem: int | None, ngay_dang: str | None) -> float:
    """Điểm để xếp ưu tiên trước khi gọi AI: lượt xem (log) cộng độ mới."""
    d = math.log10((luot_xem or 0) + 10)
    if ngay_dang:
        try:
            t = datetime.fromisoformat(ngay_dang.replace("Z", "+00:00"))
            so_ngay = (datetime.now(timezone.utc) - t).days
            d += max(0.0, 2.0 - so_ngay / 180)  # trong 1 năm gần đây được cộng điểm
        except ValueError:
            pass
    return round(d, 3)
