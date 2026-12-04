"""Link gửi tay (nút "Gửi sang tool" hoặc dán link): Reddit, TikTok, Instagram, Facebook, X, YouTube, Dailymotion..."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse, urlunparse

from ..db import CSDL
from .chung import ClipTimThay, KetQuaQuet, luu_clip

TEN_MIEN = {
    "reddit.com": "reddit", "redd.it": "reddit", "tiktok.com": "tiktok", "instagram.com": "instagram",
    "facebook.com": "facebook", "fb.watch": "facebook", "x.com": "x", "twitter.com": "x",
    "youtube.com": "youtube", "youtu.be": "youtube", "dailymotion.com": "dailymotion", "dai.ly": "dailymotion",
    "streamable.com": "streamable", "newsflare.com": "newsflare", "viralhog.com": "viralhog",
}


def nhan_dien(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    for mien, ten in TEN_MIEN.items():
        if host == mien or host.endswith("." + mien):
            return ten
    return "khac"


def chuan_hoa(url: str) -> tuple[str, str | None]:
    """Trả (nền tảng, mã gốc nếu tự đọc được từ link). Mã gốc giúp nhận ra trùng mà không cần tải."""
    url = url.strip()
    nt = nhan_dien(url)
    u = urlparse(url)
    p = u.path
    m = None
    if nt == "youtube":
        if u.hostname and u.hostname.endswith("youtu.be"):
            m = p.strip("/").split("/")[0]
        elif "/shorts/" in p:
            m = p.split("/shorts/")[1].split("/")[0]
        else:
            m = parse_qs(u.query).get("v", [None])[0]
    elif nt == "dailymotion":
        mm = re.search(r"/video/([a-zA-Z0-9]+)", p) or re.search(r"dai\.ly/([a-zA-Z0-9]+)", url)
        m = mm.group(1) if mm else None
    elif nt == "reddit":
        mm = re.search(r"/comments/([a-z0-9]+)", p)
        m = mm.group(1) if mm else None
    elif nt == "tiktok":
        mm = re.search(r"/video/(\d+)", p)
        m = mm.group(1) if mm else None
    elif nt == "x":
        mm = re.search(r"/status/(\d+)", p)
        m = mm.group(1) if mm else None
    elif nt == "instagram":
        mm = re.search(r"/(?:reel|p|tv)/([A-Za-z0-9_-]+)", p)
        m = mm.group(1) if mm else None
    return nt, m


def bo_tham_so(url: str) -> str:
    u = urlparse(url.strip())
    return urlunparse((u.scheme, u.netloc.lower(), u.path.rstrip("/"), "", "", ""))


def doc_thong_tin(url: str) -> dict:
    """Đọc tiêu đề, mô tả, người đăng, ngày đăng, độ dài bằng yt-dlp (không tải video)."""
    import yt_dlp

    with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True, "noplaylist": True}) as ydl:
        return ydl.extract_info(url, download=False)


def them_link(csdl: CSDL, cfg: dict, url: str, doc=doc_thong_tin) -> tuple[str, int | None]:
    """Trả (thông báo, id clip). Link đã có thì bỏ qua."""
    nt, ma = chuan_hoa(url)
    if ma and csdl.tim_clip(nt, ma):
        return "Đã có clip này rồi, bỏ qua", None
    try:
        info = doc(url)
    except Exception as e:
        return f"Không đọc được link: {str(e)[:200]}", None
    if info.get("_type") == "playlist" and info.get("entries"):
        info = info["entries"][0]
    ma = ma or str(info.get("id") or bo_tham_so(url))
    ngay = None
    if info.get("timestamp"):
        ngay = datetime.fromtimestamp(info["timestamp"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    elif info.get("upload_date"):
        d = info["upload_date"]
        ngay = f"{d[:4]}-{d[4:6]}-{d[6:]}T00:00:00Z"
    c = ClipTimThay(
        nen_tang=nt, ma_goc=ma, url=url.strip(), tieu_de=info.get("title") or "",
        mo_ta=info.get("description") or "", nguoi_dang=info.get("uploader") or info.get("channel") or "",
        ngay_dang=ngay, do_dai=info.get("duration"), luot_xem=info.get("view_count"),
        them={"trinh_tai": info.get("extractor_key")},
    )
    kq = KetQuaQuet()
    clip_id = luu_clip(csdl, cfg, c, kq, cach_vao="gui_tay")
    if clip_id is None:
        if kq.bo_qua_da_co:
            return "Đã có clip này rồi, bỏ qua", None
        return f"Clip dài {c.do_dai:.0f} giây, ngoài khoảng cho phép", None
    r = csdl.lay_clip(clip_id)
    if r["nhan"] == "do":
        return f"Đã lưu nhưng bị loại: {r['ly_do_nhan']}", clip_id
    return f"Đã thêm vào hàng đợi: {c.tieu_de[:60]}", clip_id
