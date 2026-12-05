"""Chạy việc dài (quét, tải, phân tích, viết kịch bản, đọc giọng, dựng) ở nền cho giao diện web.

Mỗi lúc chỉ chạy một việc (đúng nguyên tắc làm tuần tự). Nhật ký từng dòng giữ lại để giao diện hiển thị.
"""
from __future__ import annotations

import threading
import traceback
from collections import deque
from pathlib import Path

from .db import CSDL, bay_gio
from .pause import CongTacDung, DangTamDung
from .thong_bao import bao_len_may

_ENGINE = {}


def _engine_giong(cfg):
    if "e" not in _ENGINE:
        from .giong.engine import OmniVoiceEngine
        from .giong.kiem_tra import NgheWhisper
        _ENGINE["e"] = (OmniVoiceEngine(cfg["giong"]["num_step"]), NgheWhisper(cfg["phan_tich"]))
    return _ENGINE["e"]


# ---------- các việc: hàm(csdl, cfg, ct, bao, **tham_so) ----------
def v_quet(csdl, cfg, ct, bao, nguon=None):
    from .sources.chung import HetHanMucNguon, loc_lai
    ct.kiem_tra()
    so = loc_lai(csdl, cfg)
    if so:
        bao(f"Lọc lại hàng đợi: loại {so} clip không phải giao thông")
    ds = []
    if cfg["nguon"]["youtube"]["bat"] and nguon in (None, "youtube"):
        from .sources.youtube import YouTube
        ds.append((YouTube(cfg, csdl), cfg["nguon"]["youtube"]["tu_khoa"]))
    if cfg["nguon"]["dailymotion"]["bat"] and nguon in (None, "dailymotion"):
        from .sources.dailymotion import Dailymotion
        ds.append((Dailymotion(cfg, csdl), cfg["nguon"]["dailymotion"]["tu_khoa"]))
    for n, tu_ds in ds:
        for tu in tu_ds:
            try:
                kq = n.quet(tu)
                bao(f"[{n.ten}] '{tu}': tìm thấy {kq.tim_thay}, mới {kq.moi}, đã có {kq.bo_qua_da_co}, loại {kq.loai}")
            except HetHanMucNguon as e:
                bao(f"[{n.ten}] dừng nguồn này: {e}")
                break
            except Exception as e:
                bao(f"[{n.ten}] '{tu}' lỗi: {str(e)[:150]}")


def v_tai(csdl, cfg, ct, bao, so=20):
    from .media.tai import tai_hang_doi
    ct.kiem_tra()
    d = tai_hang_doi(csdl, cfg, int(so), bao=bao)
    bao(f"Đã tải {d['da_tai']}, trùng {d['trung']}, gần giống {d['gan_giong']}, lỗi {d['loi']}")
    if d.get("dung"):
        raise RuntimeError(d["dung"])


def v_tai_lai_loi(csdl, cfg, ct, bao, so=20):
    from .media.tai import dat_lai_loi
    bao(f"Đưa {dat_lai_loi(csdl)} clip lỗi về hàng đợi, tải lại...")
    v_tai(csdl, cfg, ct, bao, so)


def v_phan_tich(csdl, cfg, ct, bao, so=10):
    from .ai.chon import tao_ai
    from .phan_tich import phan_tich_hang_doi
    ai = tao_ai(cfg, csdl=csdl)
    bao(f"AI: {ai.ten}")
    d = phan_tich_hang_doi(csdl, cfg, ai, ct, int(so), bao)
    bao(f"Xong {d['xong']}, điểm thấp {d['diem_thap']}, loại {d['loai']}, lỗi {d['loi']}")


def v_viet_kich_ban(csdl, cfg, ct, bao, bo_id):
    from . import kich_ban
    from .ai.chon import tao_ai
    kb_id = kich_ban.viet(csdl, cfg, tao_ai(cfg, csdl=csdl), ct, int(bo_id), bao)
    bao(f"Xong kịch bản {kb_id}")


def v_sua_cau(csdl, cfg, ct, bao, kb_id, so, yeu_cau):
    from . import kich_ban
    from .ai.chon import tao_ai
    moi = kich_ban.sua_cau(csdl, cfg, tao_ai(cfg, csdl=csdl), ct, int(kb_id), so, yeu_cau)
    bao(f"Câu {so} mới: {moi['ko']}")


def v_tao_mau(csdl, cfg, ct, bao, ten):
    from .giong import doc
    engine, nghe = _engine_giong(cfg)
    for t in (list(cfg["giong"]["mo_ta"]) if ten == "tat-ca" else [ten]):
        bao(f"Giọng {t}:")
        doc.tao_mau(cfg, engine, nghe, t, 4, bao)


def v_chon_mau(csdl, cfg, ct, bao, ten, so):
    from .giong import doc
    engine, _ = _engine_giong(cfg)
    bao(f"Đã lưu hồ sơ giọng: {doc.chon_mau(cfg, engine, ten, int(so))}")


def v_doc(csdl, cfg, ct, bao, kb_id):
    from . import kich_ban
    from .ai.chon import tao_ai
    from .giong import doc
    kb_id = int(kb_id)
    ai = tao_ai(cfg, csdl=csdl)

    def rut_gon(so, cho_giay):
        am = max(4, int(cho_giay * cfg["kich_ban"]["am_tiet_moi_giay"] * 0.95))
        moi = kich_ban.sua_cau(csdl, cfg, ai, ct, kb_id, so, f"Rút gọn câu để đọc vừa {cho_giay:.1f} giây (tối đa khoảng {am} âm tiết Hangul), giữ ý chính.")
        kich_ban.duyet(csdl, kb_id)
        return moi

    engine, nghe = _engine_giong(cfg)
    d = doc.doc_kich_ban(csdl, cfg, kb_id, engine, nghe, ct, rut_gon, bao)
    bao(f"Đọc xong {d['xong']} câu, cần nghe lại {d['can_kiem_tra']}, bỏ qua {d['bo_qua']}")


def v_dung(csdl, cfg, ct, bao, kb_id, den=None):
    from .render.dung import Dung
    d = Dung(csdl, cfg, int(kb_id), ct, bao)
    out = d.xuat(float(den) if den else None)
    bao(f"Xong: {out}")


def v_thu_ai(csdl, cfg, ct, bao, ten=None):
    from .ai.chon import tao_ai
    ai = tao_ai(cfg, ten, csdl)
    bao(f"Gọi thử {ai.ten}...")
    bao("OK, AI dùng được" if ai.thu() else "AI trả lời nhưng không đúng mẫu")


VIEC = {
    "quet": ("Quét nguồn", v_quet), "tai": ("Tải clip", v_tai), "tai_lai_loi": ("Tải lại clip lỗi", v_tai_lai_loi), "phan_tich": ("Phân tích", v_phan_tich),
    "viet_kich_ban": ("Viết kịch bản", v_viet_kich_ban), "sua_cau": ("Sửa câu", v_sua_cau),
    "tao_mau": ("Tạo mẫu giọng", v_tao_mau), "chon_mau": ("Lưu hồ sơ giọng", v_chon_mau),
    "doc": ("Đọc giọng", v_doc), "dung": ("Dựng video", v_dung), "thu_ai": ("Kiểm tra AI", v_thu_ai),
}


class BoChayViec:
    def __init__(self, cfg: dict, duong_db: str | Path):
        self.cfg, self.duong_db = cfg, str(duong_db)
        self.khoa = threading.Lock()
        self.nhat_ky: deque[str] = deque(maxlen=400)
        self.dang_chay: str | None = None
        self.ket_thuc: str | None = None

    def bao(self, dong: str) -> None:
        self.nhat_ky.append(f"{bay_gio()[11:19]} {dong}")
        print(dong, flush=True)

    def trang_thai(self) -> dict:
        return {"dang_chay": self.dang_chay, "ket_thuc": self.ket_thuc, "nhat_ky": list(self.nhat_ky)[-80:]}

    def chay(self, ten: str, **tham_so) -> str | None:
        """Bắt đầu việc. Trả lý do nếu không chạy được."""
        if ten not in VIEC:
            return "Không có việc này"
        with self.khoa:
            if self.dang_chay:
                return f"Đang chạy '{self.dang_chay}', chờ xong đã"
            self.dang_chay = VIEC[ten][0]
        threading.Thread(target=self._chay, args=(ten, tham_so), daemon=True).start()
        return None

    def _chay(self, ten, tham_so):
        nhan, f = VIEC[ten]
        csdl = CSDL(self.duong_db)
        ct = CongTacDung(csdl, bao_len_may)
        self.bao(f"▶ {nhan}")
        try:
            f(csdl, self.cfg, ct, self.bao, **tham_so)
            self.ket_thuc = f"{nhan}: xong"
        except DangTamDung as e:
            self.ket_thuc = f"{nhan}: dừng vì {e}"
            self.bao(f"■ Tool đang dừng: {str(e)[:200]}")
        except Exception as e:
            self.ket_thuc = f"{nhan}: lỗi"
            self.bao(f"✖ Lỗi: {type(e).__name__}: {str(e)[:300]}")
            csdl.ghi("LOI", traceback.format_exc()[-2000:])
        finally:
            csdl.conn.close()
            self.dang_chay = None
