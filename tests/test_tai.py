import shutil
import subprocess
import threading
import urllib.request

import pytest

from xuongvideo.db import DA_TAI, TRUNG
from xuongvideo.media.tai import tai_hang_doi
from xuongvideo.may_chu import tao_may_chu
from xuongvideo.sources.chung import ClipTimThay, KetQuaQuet, luu_clip

can_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="cần ffmpeg")


def _video(duong, nguon="testsrc2", w=640, h=360, logo=False):
    vf = f"scale={w}:{h}" + (",drawbox=x=iw-80:y=10:w=60:h=25:color=red:t=fill" if logo else "")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"{nguon}=duration=12:size=640x360:rate=25",
                    "-vf", vf, "-y", str(duong)], check=True)


@can_ffmpeg
def test_tai_va_nhan_ra_dang_lai(cfg, csdl, tmp_path):
    goc = tmp_path / "goc.mp4"
    dang_lai = tmp_path / "dang_lai.mp4"
    khac = tmp_path / "khac.mp4"
    _video(goc)
    _video(dang_lai, w=1280, h=720, logo=True)  # cùng clip, to hơn, thêm logo
    _video(khac, nguon="smptebars")
    nguon = {"u1": goc, "u2": dang_lai, "u3": khac}
    for i, u in enumerate(nguon, 1):
        luu_clip(csdl, cfg, ClipTimThay("youtube", u, u, tieu_de="Car cuts me off", ngay_dang=f"2026-01-0{i}T00:00:00Z", do_dai=12), KetQuaQuet())

    def tai_gia(url, thu_muc):
        thu_muc.mkdir(parents=True, exist_ok=True)
        f = thu_muc / "video.mp4"
        shutil.copy(nguon[url], f)
        return f, {"duration": 12}

    d = tai_hang_doi(csdl, cfg, tai=tai_gia, bao=lambda *a: None)
    # mới đăng trước: u3, u2, u1. u1 (tải sau cùng) trùng u2.
    assert d == {"da_tai": 2, "trung": 1, "gan_giong": 0, "loi": 0}
    assert csdl.tim_clip("youtube", "u1")["trang_thai"] == TRUNG
    assert csdl.tim_clip("youtube", "u3")["trang_thai"] == DA_TAI


def test_nut_gui_sang_tool(cfg, csdl, monkeypatch):
    import xuongvideo.may_chu as mc

    monkeypatch.setattr(mc, "them_link", lambda c, cfg, url: ("Đã thêm vào hàng đợi: x", 1))
    srv = tao_may_chu(cfg, str(cfg["chung"]["thu_muc_du_lieu"] / "x.db"), 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cong = srv.server_address[1]
    trang = urllib.request.urlopen(f"http://127.0.0.1:{cong}/").read().decode()
    assert "Gửi sang tool" in trang
    import json
    tt = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{cong}/api/trang-thai").read())
    assert tt["bookmarklet"].startswith("javascript:")
    r = urllib.request.urlopen(f"http://127.0.0.1:{cong}/gui?url=https%3A%2F%2Fwww.reddit.com%2Fr%2Fa%2Fcomments%2Fabc%2F").read().decode()
    assert "Đã thêm" in r and "window.close" in r
    srv.shutdown()


def test_thieu_curl_cffi_khong_danh_dau_hong(cfg, csdl):
    from xuongvideo.db import LOI, MOI
    from xuongvideo.media.tai import dat_lai_loi
    for i in range(3):
        luu_clip(csdl, cfg, ClipTimThay("dailymotion", f"x{i}", f"https://www.dailymotion.com/video/x{i}", tieu_de=f"Dashcam crash {i}", do_dai=30), KetQuaQuet())

    def tai_loi(url, thu_muc):
        raise RuntimeError("\x1b[0;31mERROR:\x1b[0m [dailymotion] x0: The extractor is attempting impersonation, but none of these impersonate targets are available")

    bao = []
    d = tai_hang_doi(csdl, cfg, 10, tai=tai_loi, bao=bao.append)
    assert "curl_cffi" in d["dung"] and d["loi"] == 0 and "\x1b" not in bao[-1]
    assert csdl.dem_theo_trang_thai().get(MOI) == 3

    def tai_hong(url, thu_muc):
        raise RuntimeError("\x1b[0;31mERROR:\x1b[0m video removed")

    d = tai_hang_doi(csdl, cfg, 10, tai=tai_hong, bao=bao.append)
    assert d["loi"] == 3 and "\x1b" not in bao[-1] and "[0;31m" not in bao[-1]
    assert dat_lai_loi(csdl) == 3 and csdl.dem_theo_trang_thai().get(MOI) == 3
