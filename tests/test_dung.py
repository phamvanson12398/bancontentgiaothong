import json
import shutil
import subprocess

import numpy as np
import pytest

from xuongvideo import kich_ban
from xuongvideo.db import DA_DUNG, DA_PHAN_TICH
from xuongvideo.giong.engine import ghi_wav
from xuongvideo.pause import CongTacDung
from xuongvideo.render.dong_thoi_gian import DongThoiGian
from xuongvideo.render.dung import Dung
from xuongvideo.sources.chung import ClipTimThay, KetQuaQuet, luu_clip
from tests.test_kich_ban import AIKichBan, _kich_ban_mau

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="cần ffmpeg")


def test_dong_thoi_gian():
    d = {"clip": [{"vi_tri": 1, "doan_cat": [2, 12], "cau": [], "hieu_ung": [
        {"loai": "dung_hinh", "t": 5, "giu_giay": 3}, {"loai": "tua_cham", "t": 8, "den": 9}]}]}
    g = DongThoiGian(d)
    assert [(m.loai, m.src_a, m.src_b) for m in g.manh] == [("thuong", 2, 5), ("dung", 5, 5), ("thuong", 5, 9), ("cham", 7, 9), ("thuong", 9, 12)]
    assert g.tong == pytest.approx(10 + 3 + 4)        # 10s gốc + 3s dừng + 2s gốc phát chậm 0.5x
    assert g.ra_ngoai(1, 5) == pytest.approx(3)        # câu ở giây 5 bắt đầu đúng lúc dừng hình
    assert g.ra_ngoai(1, 10) == pytest.approx(3 + 3 + 4 + 4 + 1)
    assert g.tim(4).loai == "dung" and g.tim(4).src(4) == 5


@pytest.fixture
def du_an(cfg, csdl, tmp_path):
    ids = []
    for i, (ma, vai) in enumerate((("a", 1), ("b", 2), ("c", 3))):
        f = tmp_path / f"{ma}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=duration=31:size=1280x720:rate=25",
                        "-f", "lavfi", "-i", f"sine=frequency={300 + 200 * i}:duration=31", "-shortest", "-y", str(f)], check=True)
        cid = luu_clip(csdl, cfg, ClipTimThay("youtube", ma, f"https://y/{ma}", tieu_de=ma, nguoi_dang="Joe", ngay_dang="2026-11-01T00:00:00Z", do_dai=31), KetQuaQuet())
        csdl.sua_clip(cid, trang_thai=DA_PHAN_TICH, vai=vai, diem_ai=8, file_video=str(f))
        csdl.luu_phan_tich(cid, "B", "B2", "gia", "", {"khung_cat": [{"t": 0, "x": 0.5}, {"t": 10, "x": 0.3}],
                                                    "che_mo": [{"loai": "bien_so", "t": 2, "den": 6, "khung": [0.4, 0.6, 0.1, 0.05]},
                                                               {"loai": "chu_nuoc_ngoai", "t": 0, "den": 30}]})
        ids.append(cid)
    cur = csdl.conn.execute("INSERT INTO bo_ba (clip1, clip2, clip3, diem, trang_thai, tao_luc) VALUES (?,?,?,0,'da_chon','x')", ids)
    csdl.conn.commit()
    d = _kich_ban_mau(ids)
    for cl in d["clip"]:
        cl["hieu_ung"][1]["khung"] = [0.45, 0.4, 0.15, 0.2]
        cl["hieu_ung"][0]["khung"] = [0.3, 0.3, 0.2, 0.2]
        cl["hieu_ung"].append({"loai": "tua_cham", "t": 15, "den": 17, "vat": "x", "giu_giay": None})
    d["clip"][1]["cau"].append({"loai": "chu_hanh_dong", "t": 8, "giong": None, "ko": "갑자기 넘어짐", "vi": ""})
    kb_id = kich_ban.viet(csdl, cfg, AIKichBan([d]), CongTacDung(csdl), cur.lastrowid, bao=lambda *a: None)
    kich_ban.duyet(csdl, kb_id)
    # giọng giả: mỗi câu 1 giây tiếng bíp
    thu = cfg["chung"]["thu_muc_du_lieu"] / "giong_doc" / f"kb_{kb_id}"
    kq = {}
    for cl in kich_ban.lay(csdl, kb_id)["clip"]:
        for c in cl["cau"]:
            if c["loai"] == "dan":
                f = thu / f"{c['so']}.wav"
                ghi_wav(f, 0.3 * np.sin(np.linspace(0, 2 * np.pi * 440, 24000)))
                kq[c["so"]] = {"so": c["so"], "ko": c["ko"], "file": str(f), "do_dai": 1.0}
    (thu / "ket_qua.json").write_text(json.dumps(kq, ensure_ascii=False), encoding="utf-8")
    return kb_id, ids


def test_dung_video_day_du(cfg, csdl, du_an):
    kb_id, ids = du_an
    cfg["dung"]["preset"] = "ultrafast"
    cfg["dung"]["fps"] = 10
    d = Dung(csdl, cfg, kb_id, CongTacDung(csdl), bao=lambda *a: None)
    out = d.xuat()
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", str(out)],
                       capture_output=True, text=True)
    info = json.loads(p.stdout)
    assert {s["codec_type"] for s in info["streams"]} == {"video", "audio"}
    v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    assert (v["width"], v["height"]) == (1080, 1920)
    assert float(info["format"]["duration"]) == pytest.approx(d.dtg.tong, abs=0.5)
    thu = out.parent
    assert (thu / "capcut" / "loi_dan.srt").exists() and (thu / "capcut" / "clip_1.mp4").exists() and (thu / "caption.txt").exists()
    assert all(csdl.lay_clip(i)["trang_thai"] == DA_DUNG for i in ids)
    assert csdl.conn.execute("SELECT trang_thai FROM bo_ba").fetchone()[0] == "da_xuat"


def test_khung_mau(cfg, csdl, du_an, tmp_path):
    """Vẽ vài khung để mắt người kiểm tra (lưu ảnh), và kiểm tra nền trắng + vùng video đúng chỗ."""
    import cv2
    kb_id, _ = du_an
    d = Dung(csdl, cfg, kb_id, CongTacDung(csdl), bao=lambda *a: None)
    dung = [m for m in d.dtg.manh if m.loai == "dung"][0]
    for ten, T in (("dau", 0.5), ("dung", dung.out_a + 0.6), ("bong", d.dtg.ra_ngoai(1, 8) + 0.5)):
        k = d.ve_khung(T)
        assert k.shape == (1920, 1080, 3)
        assert k[50, 50].tolist() == [255, 255, 255]        # nền trắng
        cv2.imwrite(str(tmp_path / f"khung_{ten}.png"), k)
