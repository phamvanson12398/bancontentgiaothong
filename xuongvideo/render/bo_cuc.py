"""Bố cục 9:16 và vẽ chữ tiếng Hàn (Black Han Sans cho tiêu đề, Noto Sans KR đậm cho phụ đề)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
VIDEO_Y, VIDEO_S = 470, 1080          # vùng video vuông 1:1: y 470 -> 1550
TIEU_DE_Y = (140, 420)
PHAI_AN_TOAN = W - 150                # tránh cột nút TikTok bên phải
DUOI_AN_TOAN = 1540
TRAI = 40

DO = (225, 29, 46)
VANG = (255, 212, 0)
CAM = (255, 107, 0)
DEN = (0, 0, 0)
TRANG = (255, 255, 255)
XAM = (120, 124, 132)
MAU_BEN = [(59, 130, 246), (249, 115, 22), (34, 197, 94), (168, 85, 247), (236, 72, 153)]

THU_MUC_FONT = Path(__file__).resolve().parent.parent / "fonts"


@lru_cache(maxsize=64)
def font_tieu_de(co: int):
    return ImageFont.truetype(str(THU_MUC_FONT / "BlackHanSans.ttf"), co)


@lru_cache(maxsize=64)
def font_chu(co: int, dam: str = "Bold"):
    f = ImageFont.truetype(str(THU_MUC_FONT / "NotoSansKR.ttf"), co)
    try:
        f.set_variation_by_name(dam)
    except Exception:
        pass
    return f


def ngat_dong(chu: str, font, rong_toi_da: int) -> list[str]:
    """Ngắt dòng theo từ; từ quá dài thì ngắt theo ký tự (tiếng Hàn ngắt được giữa chữ)."""
    dong, hien = [], ""
    for tu in chu.split():
        thu = (hien + " " + tu).strip()
        if font.getlength(thu) <= rong_toi_da:
            hien = thu
            continue
        if hien:
            dong.append(hien)
        hien = ""
        for ch in tu:
            if font.getlength(hien + ch) > rong_toi_da and hien:
                dong.append(hien)
                hien = ch
            else:
                hien += ch
    if hien:
        dong.append(hien)
    return dong or [""]


def _phan_nhan(chu: str, tu_nhan: list[str]) -> list[tuple[str, bool]]:
    """Chia câu thành các đoạn (chữ, có phải từ nhấn không)."""
    doan = [(chu, False)]
    for t in [x for x in tu_nhan if x]:
        moi = []
        for s, nhan in doan:
            if nhan or t not in s:
                moi.append((s, nhan))
                continue
            phan = s.split(t)
            for i, p in enumerate(phan):
                if p:
                    moi.append((p, False))
                if i < len(phan) - 1:
                    moi.append((t, True))
        doan = moi
    return doan


def ve_dong_nhieu_mau(ve: ImageDraw.ImageDraw, cx: int, y: int, doan, font, vien: int = 0, mau_vien=DEN) -> None:
    rong = sum(font.getlength(s) for s, _ in doan)
    x = cx - rong / 2
    for s, mau in doan:
        ve.text((x, y), s, font=font, fill=mau, stroke_width=vien, stroke_fill=mau_vien)
        x += font.getlength(s)


def _vua_rong(chu: str, rong: int, co_max: int, co_min: int, lay_font):
    co = co_max
    while co > co_min and lay_font(co).getlength(chu) > rong:
        co -= 4
    return lay_font(co)


def nen_tinh(tieu_de: dict, nguon: str) -> Image.Image:
    """Nền trắng + tiêu đề 2 dòng (dòng 1 đỏ, dòng 2 vàng viền đen, từ nhấn đổi màu) + dòng ghi nguồn."""
    anh = Image.new("RGB", (W, H), TRANG)
    ve = ImageDraw.Draw(anh)
    nhan = tieu_de.get("tu_nhan") or []
    d1, d2 = tieu_de.get("dong1", ""), tieu_de.get("dong2", "")
    f1 = _vua_rong(d1, 960, 118, 60, font_tieu_de)
    f2 = _vua_rong(d2, 960, 118, 60, font_tieu_de)
    ve_dong_nhieu_mau(ve, W // 2, 160, [(s, CAM if n else DO) for s, n in _phan_nhan(d1, nhan)], f1, 3, TRANG)
    ve_dong_nhieu_mau(ve, W // 2, 290, [(s, DO if n else VANG) for s, n in _phan_nhan(d2, nhan)], f2, 9, DEN)
    if nguon:
        ve.text((TRAI, VIDEO_Y + VIDEO_S + 10), _cat(nguon, 60), font=font_chu(26, "Medium"), fill=XAM)
    return anh


def _cat(s: str, n: int) -> str:
    return s if len(s) <= n else s[: n - 1] + "…"
