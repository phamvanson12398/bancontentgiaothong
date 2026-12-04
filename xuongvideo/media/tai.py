"""Tải clip bằng yt-dlp, rồi kiểm tra trùng bằng vân tay hình ảnh."""
from __future__ import annotations

import json
from pathlib import Path

from ..db import CSDL, DA_TAI, GAN_GIONG, LOI, MOI, TRUNG
from .van_tay import so_sanh, tinh_van_tay


def tai_video(url: str, thu_muc: Path) -> tuple[Path, dict]:
    import yt_dlp

    thu_muc.mkdir(parents=True, exist_ok=True)
    opts = {
        "quiet": True, "noplaylist": True,
        "format": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/bv*[height<=1080]+ba/b",
        "merge_output_format": "mp4",
        "outtmpl": str(thu_muc / "video.%(ext)s"),
        "writeinfojson": False,
    }
    if "youtube.com" in url or "youtu.be" in url:
        # Lấy bình luận để tìm lời kể của chính người đăng (hậu trường)
        opts["getcomments"] = True
        opts["extractor_args"] = {"youtube": {"max_comments": ["200"], "comment_sort": ["top"]}}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
    files = sorted(thu_muc.glob("video.*"))
    if not files:
        raise RuntimeError("Tải xong nhưng không thấy file video")
    tt = {k: info.get(k) for k in ("id", "title", "uploader", "description", "duration", "width", "height", "webpage_url")}
    tt["binh_luan_nguoi_dang"] = [c.get("text", "") for c in (info.get("comments") or []) if c.get("author_is_uploader")][:10]
    tt["binh_luan_hang_dau"] = [c.get("text", "")[:300] for c in (info.get("comments") or [])[:5]]
    (thu_muc / "thong_tin.json").write_text(json.dumps(tt, ensure_ascii=False, indent=1), encoding="utf-8")
    return files[0], info


def tai_hang_doi(csdl: CSDL, cfg: dict, gioi_han: int = 20, tai=tai_video, van_tay=tinh_van_tay, bao=print) -> dict:
    """Tải các clip mới (mới đăng trước). Trùng clip đã có thì đánh dấu bỏ qua."""
    goc = Path(cfg["chung"]["thu_muc_du_lieu"]) / "clip"
    dem = {"da_tai": 0, "trung": 0, "gan_giong": 0, "loi": 0}
    for c in csdl.hang_doi(MOI, gioi_han):
        thu_muc = goc / str(c["id"])
        try:
            f, info = tai(c["url"], thu_muc)
            do_dai = float(info.get("duration") or c["do_dai"] or 0)
            vt = van_tay(f, do_dai) if do_dai > 0 else None
        except Exception as e:
            csdl.sua_clip(c["id"], trang_thai=LOI)
            csdl.ghi("TAI", f"clip {c['id']} lỗi: {e}")
            dem["loi"] += 1
            bao(f"  Lỗi tải clip {c['id']}: {str(e)[:120]}")
            continue
        ket_luan, giong = (None, None)
        if vt:
            cu = csdl.conn.execute("SELECT id, van_tay, do_dai FROM clip WHERE van_tay IS NOT NULL AND id<>?", (c["id"],)).fetchall()
            ket_luan, giong = so_sanh(vt, do_dai, cu)
        tt = {"trung": TRUNG, "gan_giong": GAN_GIONG}.get(ket_luan, DA_TAI)
        csdl.sua_clip(c["id"], file_video=str(f), van_tay=vt, do_dai=do_dai, trang_thai=tt, trung_voi=giong)
        dem[ket_luan or "da_tai"] += 1
        bao(f"  {c['id']}: {c['tieu_de'][:50]} -> {tt}" + (f" (giống clip {giong})" if giong else ""))
    return dem
