import json

import numpy as np
import pytest

from xuongvideo import kich_ban
from xuongvideo.giong import doc
from xuongvideo.giong.engine import EngineGiong
from xuongvideo.giong.kiem_tra import cer
from xuongvideo.pause import CongTacDung, DangTamDung
from tests.test_kich_ban import AIKichBan, _kich_ban_mau, bo  # noqa: F401  (dùng lại fixture)


class EngineGia(EngineGiong):
    """Âm thanh giả: 0,15 giây mỗi âm tiết, chia cho tốc độ."""
    tan_so = 1000

    def __init__(self):
        self.goi = []

    def _am(self, chu, toc_do):
        n = sum(1 for ch in chu if "가" <= ch <= "힣")
        return np.zeros(int(n * 150 / (toc_do or 1)), dtype="float32")

    def doc_theo_mo_ta(self, chu, mo_ta, toc_do=None):
        self.goi.append(("mo_ta", chu, toc_do))
        return self._am(chu, toc_do)

    def doc_theo_giong(self, chu, ho_so, toc_do=None):
        self.goi.append(("giong", chu, toc_do))
        return self._am(chu, toc_do)

    def tao_ho_so(self, file_mau, chu_mau, luu):
        luu.parent.mkdir(parents=True, exist_ok=True)
        luu.write_bytes(b"pt")


def test_cer():
    assert cer("안녕하세요", "안녕하세요.") == 0
    assert cer("안녕하세요", "안녕하세여") == pytest.approx(0.2)
    assert cer("[laughter] 하하", "하하") == 0


def test_tao_mau_va_chon(cfg):
    e = EngineGia()
    ds = doc.tao_mau(cfg, e, lambda f: cfg["giong"]["cau_mau"], "dan_nam", 3, bao=lambda *a: None)
    assert len(ds) == 3 and all(x["cer"] == 0 for x in ds)
    assert doc.chon_mau(cfg, e, "dan_nam", 2).exists()


def test_cho_trong():
    cl = {"doan_cat": [0, 30], "cau": [
        {"so": "1.1", "loai": "dan", "t": 0, "giong": "dan_nam"},
        {"so": "1.2", "loai": "bong_thoai", "t": 4, "giong": None},
        {"so": "1.3", "loai": "dan", "t": 10, "giong": "dan_nam"},
        {"so": "1.4", "loai": "dan", "t": 20, "giong": "dan_nam"}],
        "hieu_ung": [{"loai": "dung_hinh", "t": 12, "giu_giay": 3}]}
    assert doc.cho_trong(cl) == {"1.1": 4, "1.3": 13, "1.4": 10}  # dừng hình 3 giây cộng vào câu 1.3


def _doc(cfg, csdl, bo, engine, nghe, rut_gon=None, ct=None):
    bo_id, ids = bo
    kb_id = kich_ban.viet(csdl, cfg, AIKichBan([_kich_ban_mau(ids)]), CongTacDung(csdl), bo_id, bao=lambda *a: None)
    kich_ban.duyet(csdl, kb_id)
    return kb_id, doc.doc_kich_ban(csdl, cfg, kb_id, engine, nghe, ct or CongTacDung(csdl), rut_gon, bao=lambda *a: None)


def test_doc_kich_ban_va_lam_tiep(cfg, csdl, bo):
    e = EngineGia()
    doc.ho_so(cfg, "dan_nam").parent.mkdir(parents=True, exist_ok=True)
    doc.ho_so(cfg, "dan_nam").write_bytes(b"pt")
    kb_id, d = _doc(cfg, csdl, bo, e, lambda f: "")
    # Whisper giả nghe "" -> sai 100% -> đọc lại đủ 3 lần, rồi báo cần nghe lại
    assert d["can_kiem_tra"] == d["xong"] + d["can_kiem_tra"] > 0
    kq = json.loads((cfg["chung"]["thu_muc_du_lieu"] / "giong_doc" / f"kb_{kb_id}" / "ket_qua.json").read_text(encoding="utf-8"))
    assert all("Whisper" in r["van_de"] for r in kq.values())
    assert all(g[0] == "giong" for g in e.goi)  # có hồ sơ thì luôn đọc bằng hồ sơ
    # Chạy lại: câu đã có thì bỏ qua
    e2 = EngineGia()
    d2 = doc.doc_kich_ban(csdl, cfg, kb_id, e2, lambda f: "", CongTacDung(csdl), bao=lambda *a: None)
    assert e2.goi == [] and d2["bo_qua"] == len(kq)


def test_cau_dai_tang_toc_roi_rut_gon(cfg, csdl, bo):
    e = EngineGia()
    goi_rut = []

    def nghe(f):
        return None

    def rut_gon(so, cho):
        goi_rut.append((so, cho))
        return {"ko": "짧게"}

    nghe_dung = lambda f: ""  # noqa: E731
    cfg["giong"]["cer_toi_da"] = 1.0  # bỏ qua kiểm tra Whisper trong bài này
    kb_id, d = _doc(cfg, csdl, bo, e, nghe_dung, rut_gon)
    kq = json.loads((cfg["chung"]["thu_muc_du_lieu"] / "giong_doc" / f"kb_{kb_id}" / "ket_qua.json").read_text(encoding="utf-8"))
    # câu 1.1 (9 âm tiết = 1,35s) có 8s: tốc độ 1
    assert kq["1.1"]["toc_do"] == 1
    # câu 1.4 dài (16 âm tiết = 2,4s) chỉ có 2s: cần x1,2 > 1,15 -> nhờ AI rút gọn
    assert any(so == "1.4" for so, _ in goi_rut) and kq["1.4"]["ko"] == "짧게"


def test_dung_khi_het_luot(cfg, csdl, bo):
    bo_id, ids = bo
    kb_id = kich_ban.viet(csdl, cfg, AIKichBan([_kich_ban_mau(ids)]), CongTacDung(csdl), bo_id, bao=lambda *a: None)
    ct = CongTacDung(csdl)
    ct.dung("hết lượt")
    e = EngineGia()
    with pytest.raises(DangTamDung):
        doc.doc_kich_ban(csdl, cfg, kb_id, e, lambda f: "", ct, bao=lambda *a: None)
    assert e.goi == []
