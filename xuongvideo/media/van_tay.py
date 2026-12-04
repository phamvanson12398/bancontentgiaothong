"""Dấu vân tay hình ảnh: nhận ra cùng một clip đăng lại ở nơi khác (kể cả bị cắt, đổi cỡ, thêm logo nhỏ)."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image

SO_KHUNG = 8


def dhash(anh: Image.Image, co: int = 8) -> int:
    g = anh.convert("L").resize((co + 1, co), Image.Resampling.LANCZOS)
    px = g.tobytes()
    bit = 0
    for y in range(co):
        for x in range(co):
            bit = (bit << 1) | (px[y * (co + 1) + x] > px[y * (co + 1) + x + 1])
    return bit


def _cat_giua(anh: Image.Image) -> Image.Image:
    # Bỏ 10% mỗi mép: đỡ ảnh hưởng của logo góc và viền đen
    w, h = anh.size
    return anh.crop((int(w * 0.1), int(h * 0.1), int(w * 0.9), int(h * 0.9)))


def tinh_van_tay(video: str | Path, do_dai: float) -> str:
    """8 khung ở 10%..90% thời lượng -> chuỗi hex 8 mã dhash."""
    ma = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(SO_KHUNG):
            t = do_dai * (0.1 + 0.8 * i / (SO_KHUNG - 1))
            out = Path(tmp) / f"{i}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                            "-vf", "scale=160:-2", "-y", str(out)], check=True)
            ma.append(dhash(_cat_giua(Image.open(out))))
    return ",".join(f"{m:016x}" for m in ma)


def khoang_cach(a: str, b: str) -> float:
    """Khoảng cách trung bình (số bit khác nhau, 0..64). Nhỏ = giống."""
    xa, xb = [int(x, 16) for x in a.split(",")], [int(x, 16) for x in b.split(",")]
    return sum(bin(x ^ y).count("1") for x, y in zip(xa, xb)) / min(len(xa), len(xb))


def so_sanh(van_tay: str, do_dai: float, cac_clip, chac_chan: float = 8, gan: float = 14):
    """Trả ('trung'|'gan_giong'|None, id clip giống nhất)."""
    tot = (None, None, 99.0)
    for c in cac_clip:
        if not c["van_tay"] or c["do_dai"] is None:
            continue
        if abs(c["do_dai"] - do_dai) > max(3.0, 0.15 * do_dai):
            continue
        k = khoang_cach(van_tay, c["van_tay"])
        if k < tot[2]:
            tot = (c["id"], c, k)
    if tot[0] is None:
        return None, None
    if tot[2] <= chac_chan:
        return "trung", tot[0]
    if tot[2] <= gan:
        return "gan_giong", tot[0]
    return None, None
