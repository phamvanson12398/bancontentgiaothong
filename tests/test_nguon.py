from PIL import Image, ImageDraw

from xuongvideo.db import LOAI, MOI
from xuongvideo.media.van_tay import _cat_giua, dhash, khoang_cach, so_sanh
from xuongvideo.sources.chung import ClipTimThay, KetQuaQuet, NguonTuQuet, luu_clip
from xuongvideo.sources.link_tay import chuan_hoa, them_link
from xuongvideo.sources.nhan import gan_nhan
from xuongvideo.sources.youtube import YouTube, doi_do_dai


def test_gan_nhan(cfg):
    assert gan_nhan(cfg, "Brake check on highway", "", "joe")[0] == "vang"
    assert gan_nhan(cfg, "Crazy crash", "Licensing: ViralHog", "x")[0] == "cam"
    assert gan_nhan(cfg, "블랙박스 사고", "", "x")[0] == "do"
    assert gan_nhan(cfg, "fatal crash", "", "x")[0] == "do"


class NguonGia(NguonTuQuet):
    """Giả lập một nguồn có 25 clip, mỗi trang 5 clip, mỗi lần tìm tối đa 2 trang."""
    ten = "gia"

    def __init__(self, cfg, csdl, ngay):
        super().__init__(cfg, csdl)
        self.ngay = ngay  # danh sách ngày đăng
        self.so_lan_goi = 0

    def trang(self, tu_khoa, sau, truoc, token):
        self.so_lan_goi += 1
        ds = sorted([d for d in self.ngay if (not sau or d > sau) and (not truoc or d < truoc)], reverse=True)
        p = token or 0
        phan = ds[p * 5:(p + 1) * 5]
        con = p < 1 and len(ds) > (p + 1) * 5
        return [ClipTimThay("gia", d, f"u/{d}", tieu_de="dashcam " + d, ngay_dang=d, do_dai=30) for d in phan], (p + 1 if con else None)


def _ngay(i):
    return f"2026-01-{i:02d}T00:00:00Z"


def test_quet_moi_truoc_lui_dan_va_bo_qua_da_co(cfg, csdl):
    n = NguonGia(cfg, csdl, [_ngay(i) for i in range(1, 26)])
    kq = n.quet("dashcam", so_trang_cu=3)
    assert kq.moi == 15
    moc = csdl.lay_moc("gia:dashcam")
    assert moc["moi_nhat"] == _ngay(25) and moc["cu_nhat"] == _ngay(11)
    # hàng đợi xếp mới trước
    assert csdl.hang_doi(MOI)[0]["ma_goc"] == _ngay(25)
    # có clip mới đăng; lần quét 2 lấy clip mới trước rồi lùi tiếp
    n.ngay += [_ngay(26), _ngay(27)]
    kq2 = n.quet("dashcam", so_trang_cu=3)
    assert kq2.moi == 12 and kq2.bo_qua_da_co == 0
    moc = csdl.lay_moc("gia:dashcam")
    assert moc["moi_nhat"] == _ngay(27) and moc["cu_nhat"] == _ngay(1) and moc["het_lich_su"] == 1
    # lần 3: không có gì mới, đã hết lịch sử -> không thêm gì
    kq3 = n.quet("dashcam")
    assert kq3.moi == 0
    assert csdl.conn.execute("SELECT COUNT(*) FROM clip").fetchone()[0] == 27


def test_clip_da_dung_khong_lam_lai(cfg, csdl):
    n = NguonGia(cfg, csdl, [_ngay(1)])
    n.quet("a")
    cid = csdl.tim_clip("gia", _ngay(1))["id"]
    csdl.sua_clip(cid, trang_thai="da_dung")
    n2 = NguonGia(cfg, csdl, [_ngay(1)])
    kq = n2.quet("b")  # từ khóa khác vẫn gặp lại clip đó
    assert kq.bo_qua_da_co == 1 and kq.moi == 0
    assert csdl.lay_clip(cid)["trang_thai"] == "da_dung"


class PhienGia:
    def __init__(self):
        self.goi = []

    def get(self, url, params=None, timeout=None):
        self.goi.append((url, params))

        class R:
            status_code = 200
            text = ""

            def raise_for_status(self):
                pass

            def json(s):
                if url.endswith("/search"):
                    return {"items": [{"id": {"videoId": "abc"}, "snippet": {"title": "Road rage", "description": "",
                            "channelTitle": "Joe", "publishedAt": "2026-11-30T10:00:00Z", "channelId": "c1"}}]}
                return {"items": [{"id": "abc", "contentDetails": {"duration": "PT1M5S"}, "statistics": {"viewCount": "1200"}}]}
        return R()


def test_youtube(cfg, csdl):
    assert doi_do_dai("PT1M5S") == 65 and doi_do_dai("PT2H") == 7200
    yt = YouTube(cfg, csdl, PhienGia())
    kq = yt.quet("road rage")
    assert kq.moi == 1
    c = csdl.tim_clip("youtube", "abc")
    assert c["do_dai"] == 65 and c["luot_xem"] == 1200 and c["url"].endswith("abc")


def test_link_tay(cfg, csdl):
    assert chuan_hoa("https://www.reddit.com/r/IdiotsInCars/comments/1abcde/some_title/") == ("reddit", "1abcde")
    assert chuan_hoa("https://youtu.be/XYZ123?t=4") == ("youtube", "XYZ123")
    assert chuan_hoa("https://www.youtube.com/shorts/Q1w2") == ("youtube", "Q1w2")
    assert chuan_hoa("https://www.tiktok.com/@a/video/7312345") == ("tiktok", "7312345")
    info = {"id": "1abcde", "title": "Guy cuts me off", "uploader": "u1", "duration": 42, "upload_date": "20261201", "description": "OP here: ..."}
    url = "https://www.reddit.com/r/IdiotsInCars/comments/1abcde/x/"
    tb, cid = them_link(csdl, cfg, url, doc=lambda u: info)
    assert cid and csdl.lay_clip(cid)["cach_vao"] == "gui_tay"
    tb2, cid2 = them_link(csdl, cfg, url + "?utm=1", doc=lambda u: info)
    assert cid2 is None and "Đã có" in tb2


def _anh(dich=0, logo=False):
    a = Image.new("RGB", (320, 180), "gray")
    d = ImageDraw.Draw(a)
    d.rectangle((60 + dich, 50, 180 + dich, 130), fill="white")
    d.ellipse((200, 40, 280, 120), fill="black")
    if logo:
        d.rectangle((280, 5, 315, 20), fill="red")  # logo nhỏ ở góc
    return a


def test_van_tay():
    a = dhash(_cat_giua(_anh()))
    b = dhash(_cat_giua(_anh(logo=True).resize((640, 360))))
    c = dhash(_cat_giua(Image.new("RGB", (320, 180), "white")))
    vt = lambda h: ",".join([f"{h:016x}"] * 8)
    assert khoang_cach(vt(a), vt(b)) <= 8
    cu = [{"id": 1, "van_tay": vt(a), "do_dai": 30.0}]
    assert so_sanh(vt(b), 31.0, cu) == ("trung", 1)
    assert so_sanh(vt(b), 90.0, cu) == (None, None)  # độ dài khác xa
    assert so_sanh(vt(c), 30.0, cu)[0] is None


def test_loc_clip_khong_phai_giao_thong(cfg, csdl):
    from xuongvideo.db import LOAI, MOI
    from xuongvideo.sources.chung import loc_lai
    from xuongvideo.sources.nhan import la_giao_thong
    assert la_giao_thong(cfg, "Idiot driver brake checks a truck on I-95")[0]
    assert la_giao_thong(cfg, "Wideorejestrator - kierowca BMW")[0]
    assert not la_giao_thong(cfg, "Road rage - official music video")[0]
    assert not la_giao_thong(cfg, "Realistic crashes #12", the="beamng drive")[0]
    assert not la_giao_thong(cfg, "My cat does a backflip")[0]
    kq = KetQuaQuet()
    a = luu_clip(csdl, cfg, ClipTimThay("youtube", "ok", "u/ok", tieu_de="Dashcam: driver runs red light"), kq)
    b = luu_clip(csdl, cfg, ClipTimThay("youtube", "game", "u/g", tieu_de="GTA 5 road rage"), kq)
    c = luu_clip(csdl, cfg, ClipTimThay("dailymotion", "nhac", "u/n", tieu_de="Dashcam", them={"loai_vi": "Chuyên mục music"}), kq)
    d = luu_clip(csdl, cfg, ClipTimThay("reddit", "tay", "u/t", tieu_de="lol"), kq, cach_vao="gui_tay")
    tt = {i: csdl.lay_clip(i)["trang_thai"] for i in (a, b, c, d)}
    assert tt == {a: MOI, b: LOAI, c: LOAI, d: MOI}  # link gửi tay không bị lọc
    # clip cũ lọt vào hàng đợi trước khi có bộ lọc: lọc lại
    csdl.sua_clip(b, trang_thai=MOI)
    assert loc_lai(csdl, cfg) == 1 and csdl.lay_clip(b)["trang_thai"] == LOAI
