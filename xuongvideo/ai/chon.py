"""Chọn AI theo cài đặt."""
from __future__ import annotations

from .base import AI


def tao_ai(cfg: dict, ten: str | None = None) -> AI:
    a = cfg["ai"]
    ten = ten or a["nha_cung_cap"]
    mau = a["mau_loi_het_luot"]
    if ten == "antigravity_cli":
        from .agy import AIAntigravity
        return AIAntigravity(mau["agy"], a["thoi_gian_cho_giay"])
    if ten == "claude_cli":
        from .claude_cli import AIClaude
        return AIClaude(mau["claude"], a.get("claude_model", "opus"), a["thoi_gian_cho_giay"])
    if ten == "gia":
        from .fake import AIGia
        return AIGia()
    raise ValueError(f"AI không hợp lệ: {ten}. Chọn antigravity_cli hoặc claude_cli.")
