import json
import shutil
import subprocess

import pytest

from xuongvideo.ai.base import AI, HetLuot, KetQuaAI
from xuongvideo.db import DA_PHAN_TICH, DA_TAI, DIEM_THAP, LOAI
from xuongvideo.media.khung_hinh import moc_tang_b
from xuongvideo.pause import CongTacDung, DangTamDung
from xuongvideo.phan_tich import phan_tich_hang_doi
from xuongvideo.sources.chung import ClipTimThay, KetQuaQuet, luu_clip

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="cần ffmpeg")

A_TOT = {"hop_le": True, "chau_au_my": True, "mau_me": False, "vai": 1, "diem": 8, "hanh_dong": [3, 7], "tom_tat": "Xe chen ngang", "ly_do": "gây tranh cãi"}
B_TOT = {"vai": 1, "diem": 8.5, "dien_bien": [{"t": 4, "mo_ta": "xe trắng chen vào"}],
         "khoanh_khac_chinh": {"t": 5, "mo_ta": "phanh gấp"},
         "cac_ben": [{"nhan": "블박차", "mo_ta": "xe quay", "lap_luan": "không kịp phanh", "can_cu": "hinh"}],
         "khung_cat": [{"t": 0, "x": 0.5}, {"t": 5, "x": 0.35}],
         "goi_y_hieu_ung": [{"loai": "dung_hinh", "t": 5, "den": 5, "vat": "xe trắng"}],
         "che_mo": [{"loai": "bien_so", "t": 4, "den": 6, "vat": "biển số xe trắng"}],
         "logo": ["ViralHog"], "hau_truong": "", "khong_chac": ["không rõ xi nhan"]}


class AIKichBan(AI):
    """AI giả trả lời theo tầng; ghi lại số ảnh mỗi lần gọi."""
    ten = "gia"

    def __init__(self, a=A_TOT, b=B_TOT, het_luot_o=None, sai_lan_dau=False):
        self.a, self.b, self.het_luot_o, self.sai = a, b, het_luot_o, sai_lan_dau
        self.goi_ds = []

    def goi(self, loi_nhac, anh=None):
        self.goi_ds.append((loi_nhac[:40], len(anh or [])))
        if self.het_luot_o and len(self.goi_ds) == self.het_luot_o:
            raise HetLuot("RESOURCE_EXHAUSTED")
        if self.sai and len(self.goi_ds) == 1:
            return KetQuaAI('{"hop_le": "có"}')
        tang_b = "phân tích một clip" in loi_nhac
        return KetQuaAI("```json\n" + json.dumps(self.b if tang_b else self.a, ensure_ascii=False) + "\n```", 1000, 100)


@pytest.fixture
def clip(cfg, csdl, tmp_path, monkeypatch):
    import xuongvideo.media.loi_thoai as lt
    monkeypatch.setattr(lt, "nghe", lambda v, t, c: {"doan": [{"t": 1.0, "den": 2.0, "chu": "Oh my god"}]})
    thu_muc = tmp_path / "clip" / "1"
    thu_muc.mkdir(parents=True)
    f = thu_muc / "video.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=duration=10:size=640x360:rate=25", "-y", str(f)], check=True)
    cid = luu_clip(csdl, cfg, ClipTimThay("youtube", "v1", "u", tieu_de="Brake check", ngay_dang="2026-11-01T00:00:00Z", do_dai=10), KetQuaQuet())
    csdl.sua_clip(cid, trang_thai=DA_TAI, file_video=str(f))
    return cid


def test_hai_tang_va_tiet_kiem_anh(cfg, csdl, clip):
    ai = AIKichBan()
    d = phan_tich_hang_doi(csdl, cfg, ai, CongTacDung(csdl), bao=lambda *a: None)
    assert d["xong"] == 1
    c = csdl.lay_clip(clip)
    assert c["trang_thai"] == DA_PHAN_TICH and c["vai"] == 1 and c["nhan"] == "cam"
    assert ai.goi_ds[0][1] == 1           # tầng A: đúng 1 ảnh lưới
    assert 2 <= ai.goi_ds[1][1] <= 9      # tầng B: 4 khung/ảnh, tối đa 36 khung
    assert (cfg["chung"]["thu_muc_du_lieu"] / "phan_tich" / f"{clip}_B.json").exists()
    # chạy lại: không gọi AI nữa
    ai2 = AIKichBan()
    csdl.sua_clip(clip, trang_thai=DA_TAI)
    phan_tich_hang_doi(csdl, cfg, ai2, CongTacDung(csdl), bao=lambda *a: None)
    assert ai2.goi_ds == []


def test_diem_thap_khong_goi_tang_b(cfg, csdl, clip):
    ai = AIKichBan(a={**A_TOT, "diem": 3})
    phan_tich_hang_doi(csdl, cfg, ai, CongTacDung(csdl), bao=lambda *a: None)
    assert csdl.lay_clip(clip)["trang_thai"] == DIEM_THAP and len(ai.goi_ds) == 1


def test_mau_me_bi_loai(cfg, csdl, clip):
    phan_tich_hang_doi(csdl, cfg, AIKichBan(a={**A_TOT, "mau_me": True}), CongTacDung(csdl), bao=lambda *a: None)
    c = csdl.lay_clip(clip)
    assert c["trang_thai"] == LOAI and c["nhan"] == "do"


def test_json_sai_chi_gui_lai_chu(cfg, csdl, clip):
    ai = AIKichBan(sai_lan_dau=True)
    phan_tich_hang_doi(csdl, cfg, ai, CongTacDung(csdl), bao=lambda *a: None)
    assert csdl.lay_clip(clip)["trang_thai"] == DA_PHAN_TICH
    assert ai.goi_ds[1][1] == 0 and ai.goi_ds[1][0].startswith("JSON dưới đây sai")


def test_het_luot_giua_chung_roi_lam_tiep(cfg, csdl, clip):
    ct = CongTacDung(csdl)
    with pytest.raises(DangTamDung):
        phan_tich_hang_doi(csdl, cfg, AIKichBan(het_luot_o=2), ct, bao=lambda *a: None)  # hết lượt ở tầng B
    assert ct.dang_dung() and ct.trang_thai()["buoc"] == "tang_b"
    assert csdl.lay_clip(clip)["trang_thai"] == DA_TAI          # không tính là lỗi
    assert ct.tiep_tuc(lambda: True)
    ai = AIKichBan()
    phan_tich_hang_doi(csdl, cfg, ai, ct, bao=lambda *a: None)
    assert len(ai.goi_ds) == 1                                   # chỉ làm tiếp tầng B
    assert csdl.lay_clip(clip)["trang_thai"] == DA_PHAN_TICH


def test_moc_tang_b():
    m = moc_tang_b(60, (20, 30), 3, 3, 36)
    assert len(m) <= 36
    trong = [t for t in m if 20 <= t <= 30]
    assert len(trong) >= 24  # 2/3 ngân sách cho đoạn hành động
