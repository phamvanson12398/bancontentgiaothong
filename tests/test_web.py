import json
import threading
import time
import urllib.error
import urllib.request

import pytest

from xuongvideo.may_chu import tao_may_chu
from xuongvideo.pause import CongTacDung


@pytest.fixture
def may(cfg, csdl):
    srv = tao_may_chu(cfg, str(cfg["chung"]["thu_muc_du_lieu"] / "x.db"), 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    goc = f"http://127.0.0.1:{srv.server_address[1]}"

    def goi(duong, than=None):
        req = urllib.request.Request(goc + duong, data=None if than is None else json.dumps(than).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    yield goi
    srv.shutdown()


def _j(kq):
    return json.loads(kq[1])


def test_trang_va_trang_thai(may):
    ma, html = may("/")
    assert ma == 200 and "Xưởng video" in html.decode()
    d = _j(may("/api/trang-thai"))
    assert d["tam_dung"] is None and d["viec"]["dang_chay"] is None and d["bookmarklet"].startswith("javascript:")
    for duong in ("/api/clip", "/api/bo-ba", "/api/kich-ban", "/api/giong", "/api/video"):
        assert may(duong)[0] == 200, duong


def test_chay_viec_nen_va_doi_ai(may):
    assert _j(may("/api/doi-ai", {"ten": "gia"}))["ok"]
    assert _j(may("/api/trang-thai"))["ai"] == "gia"
    assert _j(may("/api/viec", {"ten": "thu_ai"}))["ok"]
    for _ in range(50):
        v = _j(may("/api/trang-thai"))["viec"]
        if not v["dang_chay"]:
            break
        time.sleep(0.1)
    assert any("OK" in d for d in v["nhat_ky"])


def test_dung_va_tiep_tuc(may, csdl):
    may("/api/doi-ai", {"ten": "gia"})
    CongTacDung(csdl).dung("antigravity_cli đã hết lượt. Tool đã dừng mọi hoạt động.", {"clip_id": 7, "buoc": "tang_b"})
    d = _j(may("/api/trang-thai"))
    assert d["tam_dung"]["clip_id"] == 7
    ma, kq = may("/api/viec", {"ten": "phan_tich"})
    assert ma == 409                                     # đang dừng thì không cho chạy việc
    assert _j(may("/api/tiep-tuc", {}))["ok"]            # AI giả trả lời được -> chạy tiếp
    assert _j(may("/api/trang-thai"))["tam_dung"] is None


def test_khong_cho_mo_file_ngoai_thu_muc(may, tmp_path):
    ngoai = tmp_path.parent / "bi_mat.txt"
    ngoai.write_text("x")
    assert may("/file?p=" + str(ngoai))[0] == 403


def test_nhap_key_youtube(may, cfg, csdl):
    from xuongvideo.sources.youtube import YouTube
    cfg["nguon"]["youtube"]["api_key"] = ""
    assert _j(may("/api/trang-thai"))["youtube_key"] == ""
    assert may("/api/youtube-key", {"key": "ngan"})[0] == 400
    key = "AIzaSyD-abcdefghijklmnopqrstuvwxyz12345"
    assert may("/api/youtube-key", {"key": key})[0] == 200
    d = _j(may("/api/trang-thai"))
    assert d["youtube_key"] == "AIza…2345" and d["youtube_key_tu_web"] and key not in json.dumps(d)
    assert YouTube(cfg, csdl).key == key
    may("/api/youtube-key", {"key": ""})
    assert YouTube(cfg, csdl).key == ""
