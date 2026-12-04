"""Antigravity CLI: `agy -p "..."` (headless).

Ảnh được chép vào một thư mục làm việc riêng và nêu tên trong lời nhắc.
Cần kiểm tra trên máy thật: agy có nhận ảnh đính kèm bằng cờ riêng không;
nếu có thì sửa `_lenh` cho gọn hơn.
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from .base import AI, KetQuaAI
from .cli_chung import chay, tim_lenh


class AIAntigravity(AI):
    ten = "antigravity_cli"

    def __init__(self, mau_het_luot: list[str], thoi_gian: int = 600, model: str = ""):
        self.mau = mau_het_luot
        self.thoi_gian = thoi_gian
        self.model = model

    def _lenh(self, loi_nhac: str) -> list[str]:
        lenh = [tim_lenh("agy"), "-p", loi_nhac]
        if self.model:
            lenh += ["--model", self.model]
        return lenh

    def goi(self, loi_nhac: str, anh: list[Path] | None = None) -> KetQuaAI:
        with tempfile.TemporaryDirectory(prefix="xv_agy_") as tmp:
            ten_anh = []
            for a in anh or []:
                shutil.copy(a, Path(tmp) / Path(a).name)
                ten_anh.append(Path(a).name)
            if ten_anh:
                loi_nhac += "\n\nẢnh khung hình nằm trong thư mục hiện tại: " + ", ".join(ten_anh)
            ra = chay(self._lenh(loi_nhac), None, tmp, self.thoi_gian, self.mau)
        return KetQuaAI(ra.strip())
