"""AI giả: trả JSON mẫu, không tốn token. Dùng để thử tool và chạy test."""
from __future__ import annotations

import json
from pathlib import Path

from .base import AI, HetLuot, KetQuaAI


class AIGia(AI):
    ten = "gia"
    model = "gia"

    def __init__(self, tra_ve: dict | None = None, het_luot_sau: int | None = None):
        self.tra_ve = tra_ve or {"ok": True}
        self.het_luot_sau = het_luot_sau  # giả lập hết lượt sau N lần gọi
        self.so_lan = 0

    def goi(self, loi_nhac: str, anh: list[Path] | None = None) -> KetQuaAI:
        self.so_lan += 1
        if self.het_luot_sau is not None and self.so_lan > self.het_luot_sau:
            raise HetLuot("RESOURCE_EXHAUSTED (giả lập)")
        return KetQuaAI(json.dumps(self.tra_ve, ensure_ascii=False), token_vao=100, token_ra=20)
