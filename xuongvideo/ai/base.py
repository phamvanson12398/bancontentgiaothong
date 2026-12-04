"""Giao diện chung cho AI phân tích: Antigravity (agy) hoặc Claude (Claude Code CLI).

Phần còn lại của tool chỉ gọi `AI.goi(...)`, nên đổi AI không phải sửa chỗ khác.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path


class HetLuot(Exception):
    """AI hết lượt / hết token. Tool phải dừng mọi hoạt động."""


class LoiTamThoi(Exception):
    """Lỗi có thể thử lại (máy chủ bận, mạng chập chờn, hết thời gian chờ)."""


class LoiAI(Exception):
    """Lỗi khác từ AI."""


@dataclass
class KetQuaAI:
    van_ban: str
    token_vao: int | None = None
    token_ra: int | None = None
    tho: dict = field(default_factory=dict)

    def json(self):
        return tach_json(self.van_ban)


def tach_json(van_ban: str):
    """Lấy khối JSON trong câu trả lời (AI hay bọc trong ```json ... ```)."""
    m = re.search(r"```(?:json)?\s*(.*?)```", van_ban, re.S)
    s = m.group(1) if m else van_ban
    dau = min([i for i in (s.find("{"), s.find("[")) if i >= 0], default=-1)
    if dau < 0:
        raise ValueError("Không thấy JSON trong câu trả lời")
    return json.JSONDecoder().raw_decode(s[dau:])[0]


class AI:
    ten = "base"
    model = ""

    def goi(self, loi_nhac: str, anh: list[Path] | None = None) -> KetQuaAI:
        raise NotImplementedError

    def thu(self) -> bool:
        """Gọi thử một lệnh nhỏ: dùng cho nút Kiểm tra và nút Tiếp tục."""
        kq = self.goi('Trả lời đúng một dòng JSON: {"ok": true}')
        return bool(kq.json().get("ok"))
