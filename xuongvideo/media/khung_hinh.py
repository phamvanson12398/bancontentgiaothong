"""Cắt khung hình và ghép ảnh lưới để gửi AI ít ảnh, ít token."""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def cat_khung(video: str | Path, t: float, rong: int) -> Image.Image:
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.2f}", "-i", str(video), "-frames:v", "1",
         "-vf", f"scale={rong}:-2", "-f", "image2pipe", "-vcodec", "png", "-"],
        capture_output=True, check=True,
    )
    from io import BytesIO
    return Image.open(BytesIO(p.stdout)).convert("RGB")


def _phong(co: int):
    for ten in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(ten, co)
        except OSError:
            continue
    return ImageFont.load_default()


def ghep_luoi(anh: list[Image.Image], nhan: list[str], cot: int) -> Image.Image:
    """Ghép ảnh thành lưới, mỗi ô ghi giây ở góc trái trên."""
    w, h = anh[0].size
    hang = (len(anh) + cot - 1) // cot
    out = Image.new("RGB", (w * cot, h * hang), "black")
    ve = ImageDraw.Draw(out)
    f = _phong(max(14, h // 12))
    for i, (a, n) in enumerate(zip(anh, nhan)):
        x, y = (i % cot) * w, (i // cot) * h
        out.paste(a.resize((w, h)), (x, y))
        b = ve.textbbox((x + 6, y + 4), n, font=f)
        ve.rectangle((b[0] - 4, b[1] - 2, b[2] + 4, b[3] + 2), fill="black")
        ve.text((x + 6, y + 4), n, fill="yellow", font=f)
    return out


def moc_tang_a(do_dai: float, so: int = 9) -> list[float]:
    return [round(do_dai * (i + 0.5) / so, 2) for i in range(so)]


def moc_tang_b(do_dai: float, hanh_dong: tuple[float, float] | None, moi_giay: float, giay_ngoai: float, toi_da: int) -> list[float]:
    """Dày (moi_giay khung/giây) trong đoạn hành động, thưa ở ngoài; tổng không quá toi_da."""
    if not hanh_dong:
        hanh_dong = (0.0, do_dai)
    a, b = max(0.0, hanh_dong[0]), min(do_dai, hanh_dong[1])
    if b <= a:
        a, b = 0.0, do_dai
    ngoai = [t for t in _day(0, do_dai, 1 / giay_ngoai) if t < a or t > b]
    gioi_han_ngoai = toi_da // 3  # tối thiểu 2/3 số khung dành cho đoạn hành động
    if len(ngoai) > gioi_han_ngoai:
        buoc_n = len(ngoai) / gioi_han_ngoai
        ngoai = [ngoai[int(i * buoc_n)] for i in range(gioi_han_ngoai)]
    cho_trong = max(4, toi_da - len(ngoai))
    buoc = max(1 / moi_giay, (b - a) / cho_trong)
    trong = _day(a, b, 1 / buoc)[:cho_trong]
    moc = sorted(set(round(t, 2) for t in trong + ngoai))[:toi_da]
    return [t for t in moc if t < do_dai]


def _day(a: float, b: float, moi_giay: float) -> list[float]:
    ds, t, buoc = [], a, 1 / moi_giay
    while t < b:
        ds.append(round(t, 2))
        t += buoc
    return ds


def anh_tang_a(video, do_dai: float, thu_muc: Path) -> Path:
    """1 ảnh lưới 3x3, mỗi ô 320 px: khoảng 960x540."""
    moc = moc_tang_a(do_dai)
    anh = [cat_khung(video, t, 320) for t in moc]
    out = thu_muc / "tang_a_luoi.jpg"
    ghep_luoi(anh, [f"{t:.1f}s" for t in moc], 3).save(out, quality=85)
    return out


def anh_tang_b(video, do_dai: float, hanh_dong, cfg_pt: dict, thu_muc: Path) -> list[Path]:
    """Ghép 4 khung/ảnh (2x2, mỗi ô 512 px)."""
    moc = moc_tang_b(do_dai, hanh_dong, cfg_pt["khung_moi_giay_hanh_dong"], cfg_pt["giay_moi_khung_ngoai"], cfg_pt["toi_da_khung_b"])
    ra = []
    for i in range(0, len(moc), 4):
        nhom = moc[i:i + 4]
        anh = [cat_khung(video, t, 512) for t in nhom]
        out = thu_muc / f"tang_b_{i // 4 + 1:02d}.jpg"
        ghep_luoi(anh, [f"{t:.1f}s" for t in nhom], 2).save(out, quality=85)
        ra.append(out)
    return ra
