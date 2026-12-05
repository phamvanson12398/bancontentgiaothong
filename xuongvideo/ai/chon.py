"""Chọn AI theo cài đặt."""
from __future__ import annotations

from .base import AI


KHOA_AI = "ai_dang_dung"  # lựa chọn AI từ giao diện (ghi đè config.toml)


def ten_ai(cfg: dict, csdl=None) -> str:
    if csdl is not None:
        ten = csdl.doc(KHOA_AI)
        if ten:
            return ten
    return cfg["ai"]["nha_cung_cap"]


def tao_ai(cfg: dict, ten: str | None = None, csdl=None) -> AI:
    a = cfg["ai"]
    ten = ten or ten_ai(cfg, csdl)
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
