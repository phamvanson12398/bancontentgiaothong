"""YouTube Data API v3. Key miễn phí, 10.000 điểm/ngày: search.list = 100 điểm, videos.list = 1 điểm."""
from __future__ import annotations

import re

import requests

from .chung import ClipTimThay, HetHanMucNguon, NguonTuQuet

API = "https://www.googleapis.com/youtube/v3"


def doi_do_dai(iso: str | None) -> float | None:
    """PT1M5S -> 65.0"""
    if not iso:
        return None
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso)
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return float(d * 86400 + h * 3600 + mi * 60 + s)


KHOA_KEY = "youtube_api_key"
# Toán tử "-" của YouTube: bỏ kết quả game / mô phỏng ngay khi tìm
THE_LOAI_LOAI = {"10": "Thể loại YouTube: Âm nhạc", "20": "Thể loại YouTube: Trò chơi"}
LOAI_TRONG_CAU_TIM = "-gta -beamng -roblox -simulator -gameplay -minecraft"


def lay_key(cfg, csdl) -> str:
    """Key nhập trên giao diện (lưu trong SQLite) được ưu tiên hơn config.toml."""
    return ((csdl.doc(KHOA_KEY) if csdl else None) or cfg["nguon"]["youtube"].get("api_key") or "").strip()


class YouTube(NguonTuQuet):
    ten = "youtube"

    def __init__(self, cfg, csdl, phien: requests.Session | None = None):
        super().__init__(cfg, csdl)
        self.key = lay_key(cfg, csdl)
        self.phien = phien or requests.Session()

    def _get(self, duong: str, **tham_so) -> dict:
        if not self.key:
            raise HetHanMucNguon("chưa nhập key YouTube (trang Cài đặt hoặc config.toml)")
        r = self.phien.get(f"{API}/{duong}", params={**tham_so, "key": self.key}, timeout=30)
        if r.status_code == 403 and "quota" in r.text.lower():
            raise HetHanMucNguon("hết hạn mức API YouTube hôm nay")
        r.raise_for_status()
        return r.json()

    def trang(self, tu_khoa, sau, truoc, token):
        ts = {"part": "snippet", "q": f"{tu_khoa} {LOAI_TRONG_CAU_TIM}", "type": "video", "order": "date", "maxResults": 50,
              "videoDuration": "short"}  # short = dưới 4 phút
        if sau:
            ts["publishedAfter"] = sau
        if truoc:
            ts["publishedBefore"] = truoc
        if token:
            ts["pageToken"] = token
        d = self._get("search", **ts)
        ids = [it["id"]["videoId"] for it in d.get("items", []) if it.get("id", {}).get("videoId")]
        chi_tiet = {}
        if ids:
            v = self._get("videos", part="snippet,contentDetails,statistics", id=",".join(ids))
            chi_tiet = {it["id"]: it for it in v.get("items", [])}
        ds = []
        for it in d.get("items", []):
            vid = it.get("id", {}).get("videoId")
            if not vid:
                continue
            sn = it["snippet"]
            ct = chi_tiet.get(vid, {})
            ds.append(ClipTimThay(
                nen_tang="youtube", ma_goc=vid, url=f"https://www.youtube.com/watch?v={vid}",
                tieu_de=sn.get("title", ""), mo_ta=ct.get("snippet", {}).get("description") or sn.get("description", ""),
                nguoi_dang=sn.get("channelTitle", ""), ngay_dang=sn.get("publishedAt"),
                do_dai=doi_do_dai(ct.get("contentDetails", {}).get("duration")),
                luot_xem=int(ct.get("statistics", {}).get("viewCount", 0) or 0),
                them={"kenh_id": sn.get("channelId"), "the": ct.get("snippet", {}).get("tags") or [],
                      "the_loai": ct.get("snippet", {}).get("categoryId"),
                      "loai_vi": THE_LOAI_LOAI.get(ct.get("snippet", {}).get("categoryId"), "")},
            ))
        return ds, d.get("nextPageToken")
