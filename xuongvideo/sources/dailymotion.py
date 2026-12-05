"""Dailymotion: API tìm kiếm công khai, không cần key."""
from __future__ import annotations

import time
from datetime import datetime, timezone

import requests

from .chung import ClipTimThay, NguonTuQuet

API = "https://api.dailymotion.com/videos"
TRUONG = "id,title,description,tags,channel,created_time,duration,views_total,owner.username,url,country,language"
# Chuyên mục Dailymotion chắc chắn không phải clip giao thông thật
CHUYEN_MUC_LOAI = {"music", "videogames", "kids", "shortfilms"}


def _iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ts(iso: str) -> int:
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())


class Dailymotion(NguonTuQuet):
    ten = "dailymotion"

    def __init__(self, cfg, csdl, phien: requests.Session | None = None, cho=time.sleep):
        super().__init__(cfg, csdl)
        self.phien = phien or requests.Session()
        self.cho = cho

    def trang(self, tu_khoa, sau, truoc, token):
        so_trang = token or 1
        ts = {"search": tu_khoa, "sort": "recent", "fields": TRUONG, "limit": 100, "page": so_trang,
              "longer_than": 0.1, "shorter_than": 4}  # phút
        if sau:
            ts["created_after"] = _ts(sau) + 1
        if truoc:
            ts["created_before"] = _ts(truoc) - 1
        for lan in range(4):
            r = self.phien.get(API, params=ts, timeout=30)
            if r.status_code != 429:
                break
            self.cho(15 * (lan + 1))  # quét chậm lại khi bị báo quá nhanh
        r.raise_for_status()
        d = r.json()
        ds = [ClipTimThay(
            nen_tang="dailymotion", ma_goc=it["id"], url=it.get("url") or f"https://www.dailymotion.com/video/{it['id']}",
            tieu_de=it.get("title") or "", mo_ta=it.get("description") or "",
            nguoi_dang=it.get("owner.username") or "", ngay_dang=_iso(it["created_time"]) if it.get("created_time") else None,
            do_dai=float(it["duration"]) if it.get("duration") is not None else None,
            luot_xem=it.get("views_total"), quoc_gia=it.get("country"),
            them={"ngon_ngu": it.get("language"), "the": it.get("tags") or [], "chuyen_muc": it.get("channel"),
                  "loai_vi": f"Chuyên mục Dailymotion '{it.get('channel')}', không phải giao thông"
                  if it.get("channel") in CHUYEN_MUC_LOAI else ""},
        ) for it in d.get("list", [])]
        # Dailymotion chỉ cho xem khoảng 1.000 kết quả mỗi lần tìm; sau đó lùi mốc thời gian.
        con = d.get("has_more") and so_trang * 100 < 1000
        return ds, (so_trang + 1 if con else None)
