"""Gọi AI có thử lại, ghi số token, và dừng mọi thứ khi hết lượt."""
from __future__ import annotations

import time
from pathlib import Path

from ..db import CSDL, bay_gio
from ..pause import CongTacDung, DangTamDung
from .base import AI, HetLuot, KetQuaAI, LoiTamThoi


def goi_ai(ai: AI, csdl: CSDL, cong_tac: CongTacDung, loi_nhac: str, anh: list[Path] | None = None,
           clip_id: int | None = None, buoc: str = "", so_lan_thu_lai: int = 2, cho_giay: float = 20) -> KetQuaAI:
    """Hết lượt: bật công tắc dừng rồi ném DangTamDung (không tính là lỗi của clip).
    Lỗi tạm thời: chờ rồi thử lại. Lỗi khác: ném ra cho bước gọi xử lý (tính lượt thử lại)."""
    cong_tac.kiem_tra()
    lan = 0
    while True:
        try:
            kq = ai.goi(loi_nhac, anh)
            break
        except HetLuot as e:
            cong_tac.dung(f"{ai.ten} đã hết lượt. Tool đã dừng mọi hoạt động.",
                          {"ai": ai.ten, "clip_id": clip_id, "buoc": buoc, "loi": str(e)[:300]})
            raise DangTamDung(str(e)) from e
        except LoiTamThoi:
            lan += 1
            if lan > so_lan_thu_lai + 2:
                raise
            time.sleep(cho_giay * lan)
    csdl.conn.execute(
        "INSERT INTO luot_ai (luc, nha_cung_cap, model, clip_id, buoc, token_vao, token_ra) VALUES (?,?,?,?,?,?,?)",
        (bay_gio(), ai.ten, ai.model, clip_id, buoc, kq.token_vao, kq.token_ra),
    )
    csdl.conn.commit()
    return kq
