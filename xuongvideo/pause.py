"""Công tắc dừng chung.

Khi AI hết lượt, mọi bước (phân tích, đọc giọng, dựng) phải dừng cho tới khi
người dùng bấm "Tiếp tục". Mỗi bước gọi `kiem_tra()` trước khi làm việc.
Trạng thái lưu trong SQLite nên tắt tool đi mở lại vẫn còn.
"""
from __future__ import annotations

from typing import Callable

from .db import CSDL, bay_gio

KHOA = "tam_dung"


class DangTamDung(Exception):
    """Tool đang dừng, không được làm tiếp."""


class CongTacDung:
    def __init__(self, csdl: CSDL, bao: Callable[[str, str], None] | None = None):
        self.csdl = csdl
        self.bao = bao  # hàm gửi thông báo lên máy (tiêu đề, nội dung)

    def trang_thai(self) -> dict | None:
        return self.csdl.doc(KHOA)

    def dang_dung(self) -> bool:
        return self.trang_thai() is not None

    def kiem_tra(self) -> None:
        tt = self.trang_thai()
        if tt:
            raise DangTamDung(tt["ly_do"])

    def dung(self, ly_do: str, chi_tiet: dict | None = None) -> None:
        tt = {"ly_do": ly_do, "luc": bay_gio(), **(chi_tiet or {})}
        self.csdl.dat(KHOA, tt)
        self.csdl.ghi("DUNG", f"{ly_do} | {chi_tiet or ''}")
        if self.bao:
            try:
                self.bao("Tool đã dừng", ly_do)
            except Exception:  # thông báo hỏng không được làm hỏng việc dừng
                pass

    def tiep_tuc(self, thu: Callable[[], bool] | None = None) -> bool:
        """Người dùng bấm Tiếp tục. `thu` gọi thử một lệnh nhỏ; lỗi thì vẫn dừng."""
        if thu is not None:
            try:
                ok = thu()
            except Exception as e:
                self.csdl.ghi("DUNG", f"Thử lại vẫn lỗi: {e}")
                return False
            if not ok:
                return False
        self.csdl.dat(KHOA, None)
        self.csdl.conn.execute("DELETE FROM trang_thai_chung WHERE khoa=?", (KHOA,))
        self.csdl.conn.commit()
        self.csdl.ghi("TIEP_TUC", "Người dùng bấm Tiếp tục")
        return True
