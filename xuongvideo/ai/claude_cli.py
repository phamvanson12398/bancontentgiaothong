"""Claude Code CLI: `claude -p --output-format json`.

- Chạy trong một thư mục trống chỉ chứa ảnh: không có CLAUDE.md, không MCP, đỡ tốn token.
- Chỉ cho phép công cụ Read (xem ảnh), không cho chạy lệnh hay sửa file.
- Lời nhắc gửi qua stdin để tránh giới hạn độ dài dòng lệnh của Windows.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from .base import AI, HetLuot, KetQuaAI, LoiAI
from .cli_chung import chay, tim_lenh
from .quota import la_het_luot


class AIClaude(AI):
    ten = "claude_cli"

    def __init__(self, mau_het_luot: list[str], model: str = "opus", thoi_gian: int = 600, so_luot_toi_da: int = 30):
        self.mau = mau_het_luot
        self.model = model
        self.thoi_gian = thoi_gian
        self.so_luot = so_luot_toi_da

    def goi(self, loi_nhac: str, anh: list[Path] | None = None) -> KetQuaAI:
        with tempfile.TemporaryDirectory(prefix="xv_claude_") as tmp:
            ten_anh = []
            for a in anh or []:
                shutil.copy(a, Path(tmp) / Path(a).name)
                ten_anh.append(Path(a).name)
            if ten_anh:
                loi_nhac += "\n\nDùng công cụ Read mở lần lượt các ảnh trong thư mục hiện tại: " + ", ".join(ten_anh)
            lenh = [
                tim_lenh("claude"), "-p",
                "--output-format", "json",
                "--model", self.model,
                "--allowedTools", "Read",
                "--max-turns", str(self.so_luot),
                "--strict-mcp-config",
            ]
            ra = chay(lenh, loi_nhac, tmp, self.thoi_gian, self.mau)
        return doc_ket_qua_claude(ra, self.mau)


def doc_ket_qua_claude(ra: str, mau: list[str]) -> KetQuaAI:
    try:
        d = json.loads(ra)
    except json.JSONDecodeError as e:
        raise LoiAI(f"Claude trả về không phải JSON: {ra[:300]}") from e
    van_ban = d.get("result") or ""
    if d.get("is_error"):
        if la_het_luot(van_ban + " " + str(d.get("subtype", "")), mau):
            raise HetLuot(van_ban[:500])
        raise LoiAI(van_ban[:500] or str(d.get("subtype")))
    u = d.get("usage") or {}
    vao = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
    return KetQuaAI(van_ban, token_vao=vao or None, token_ra=u.get("output_tokens"), tho=d)
