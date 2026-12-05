"""Các lớp chữ phủ: phụ đề lời dẫn, bóng thoại, thoại gốc, chú thích hành động, chữ tiếng động, nhãn.

Mỗi lớp vẽ một lần bằng PIL thành ảnh RGBA (đã cache), rồi dán lên khung hình bằng numpy.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from .bo_cuc import (CAM, DEN, DO, MAU_BEN, PHAI_AN_TOAN, TRAI, TRANG, VANG, VIDEO_S, VIDEO_Y,
                     font_chu, font_tieu_de, ngat_dong)

RONG_CHU = PHAI_AN_TOAN - TRAI - 40


class LopPhu:
    def __init__(self, anh: Image.Image, x: int, y: int):
        a = np.asarray(anh.convert("RGBA")).astype(np.float32)
        self.bgr = a[..., [2, 1, 0]]
        self.alpha = a[..., 3:4] / 255.0
        self.x, self.y = x, y
        self.h, self.w = a.shape[:2]

    def dan(self, frame: np.ndarray, do_trong: float = 1.0, ti_le: float = 1.0) -> None:
        bgr, alpha, w, h = self.bgr, self.alpha * do_trong, self.w, self.h
        x, y = self.x, self.y
        if ti_le != 1.0:  # hiệu ứng "pop": phóng to từ giữa
            import cv2

            w2, h2 = max(1, int(w * ti_le)), max(1, int(h * ti_le))
            bgr = cv2.resize(bgr, (w2, h2))
            alpha = cv2.resize(alpha[..., 0], (w2, h2))[..., None]
            x, y, w, h = x + (w - w2) // 2, y + (h - h2) // 2, w2, h2
        H, W = frame.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        sx, sy = x0 - x, y0 - y
        vung = frame[y0:y1, x0:x1].astype(np.float32)
        a = alpha[sy:sy + y1 - y0, sx:sx + x1 - x0]
        frame[y0:y1, x0:x1] = (vung * (1 - a) + bgr[sy:sy + y1 - y0, sx:sx + x1 - x0] * a).astype(np.uint8)


def _hop_bo_goc(rong, cao, nen, vien=None, day_vien=0, bo=24):
    anh = Image.new("RGBA", (rong, cao), (0, 0, 0, 0))
    ImageDraw.Draw(anh).rounded_rectangle((0, 0, rong - 1, cao - 1), bo, fill=nen, outline=vien, width=day_vien)
    return anh


@lru_cache(maxsize=256)
def phu_de_dan(chu: str) -> LopPhu:
    """Lời dẫn: chữ trắng đậm trên hộp đen, phía dưới bên trong video."""
    f = font_chu(46, "Bold")
    dong = ngat_dong(chu, f, RONG_CHU - 48)
    cao_dong = 64
    rong = int(max(f.getlength(d) for d in dong)) + 48
    cao = cao_dong * len(dong) + 28
    anh = _hop_bo_goc(rong, cao, (0, 0, 0, 200))
    ve = ImageDraw.Draw(anh)
    for i, d in enumerate(dong):
        ve.text((rong / 2, 14 + i * cao_dong + cao_dong / 2), d, font=f, fill=TRANG, anchor="mm")
    cx = (TRAI + PHAI_AN_TOAN) // 2
    return LopPhu(anh, cx - rong // 2, VIDEO_Y + VIDEO_S - 30 - cao)


@lru_cache(maxsize=256)
def bong_thoai(chu: str, ben: str, so_mau: int, ben_trai: bool, suy_doan: bool) -> LopPhu:
    """Bóng đen bo góc, viền màu theo bên, nhãn tên màu, mũi nhọn chỉ xuống."""
    mau = MAU_BEN[so_mau % len(MAU_BEN)]
    f = font_chu(44, "Bold")
    f_nhan = font_chu(30, "Bold")
    dong = ngat_dong(("(속마음) " if suy_doan else "") + chu, f, 560)
    rong = int(max(f.getlength(d) for d in dong)) + 56
    cao_than = 60 * len(dong) + 36
    cao = cao_than + 58 + 28
    anh = Image.new("RGBA", (max(rong, 220), cao), (0, 0, 0, 0))
    ve = ImageDraw.Draw(anh)
    y0 = 44
    ve.rounded_rectangle((0, y0, rong - 1, y0 + cao_than), 28, fill=(15, 15, 15, 235), outline=mau + (255,), width=6)
    mui_x = 60 if ben_trai else rong - 60
    ve.polygon([(mui_x - 18, y0 + cao_than - 3), (mui_x + 18, y0 + cao_than - 3), (mui_x, y0 + cao_than + 26)], fill=mau + (255,))
    wn = int(f_nhan.getlength(ben)) + 32
    ve.rounded_rectangle((16, 0, 16 + wn, 52), 26, fill=mau + (255,))
    ve.text((16 + wn / 2, 26), ben, font=f_nhan, fill=TRANG, anchor="mm")
    for i, d in enumerate(dong):
        ve.text((28, y0 + 18 + i * 60), d, font=f, fill=(200, 200, 200) if suy_doan else TRANG)
    x = TRAI + 20 if ben_trai else PHAI_AN_TOAN - anh.width - 20
    y = VIDEO_Y + 70 + (0 if ben_trai else 150)
    return LopPhu(anh, x, y)


@lru_cache(maxsize=128)
def thoai_goc(chu: str) -> LopPhu:
    """Lời thoại gốc: chữ vàng to viền đen."""
    f = font_tieu_de(64)
    dong = ngat_dong(chu, f, RONG_CHU)
    anh = Image.new("RGBA", (RONG_CHU + 40, 84 * len(dong) + 30), (0, 0, 0, 0))
    ve = ImageDraw.Draw(anh)
    for i, d in enumerate(dong):
        ve.text((anh.width / 2, 15 + i * 84 + 42), d, font=f, fill=VANG, anchor="mm", stroke_width=7, stroke_fill=DEN)
    return LopPhu(anh, TRAI, VIDEO_Y + VIDEO_S - 300 - anh.height)


@lru_cache(maxsize=128)
def chu_hanh_dong(chu: str) -> LopPhu:
    """Chú thích hành động ở clip hài: chữ đỏ nghiêng, viền trắng."""
    f = font_chu(52, "Black")
    dong = ngat_dong(chu, f, RONG_CHU - 60)
    anh = Image.new("RGBA", (RONG_CHU, 74 * len(dong) + 30), (0, 0, 0, 0))
    ve = ImageDraw.Draw(anh)
    for i, d in enumerate(dong):
        ve.text((anh.width / 2, 15 + i * 74 + 37), d, font=f, fill=DO, anchor="mm", stroke_width=5, stroke_fill=TRANG)
    nghieng = anh.transform(anh.size, Image.Transform.AFFINE, (1, 0.22, -0.11 * anh.height, 0, 1, 0), Image.Resampling.BICUBIC)
    return LopPhu(nghieng, TRAI + 20, VIDEO_Y + 110)  # dưới nhãn góc trái


@lru_cache(maxsize=128)
def tieng_dong(chu: str) -> LopPhu:
    """Chữ tiếng động to (빠~앙, 끼익, 쾅, ㅋㅋ), hơi xoay."""
    f = font_tieu_de(130)
    rong = int(f.getlength(chu)) + 60
    anh = Image.new("RGBA", (rong, 190), (0, 0, 0, 0))
    ImageDraw.Draw(anh).text((rong / 2, 95), chu, font=f, fill=VANG, anchor="mm", stroke_width=10, stroke_fill=DEN)
    anh = anh.rotate(8, expand=True, resample=Image.Resampling.BICUBIC)
    cx = (TRAI + PHAI_AN_TOAN) // 2
    return LopPhu(anh, cx - anh.width // 2, VIDEO_Y + 260)


@lru_cache(maxsize=8)
def nhan(chu: str, nen=(225, 29, 46)) -> LopPhu:
    """Nhãn nhỏ góc trái trên của video: '일시정지', '◀◀ 다시 보기 0.5x'."""
    f = font_chu(38, "Black")
    rong = int(f.getlength(chu)) + 44
    anh = _hop_bo_goc(rong, 64, nen + (235,), bo=32)
    ImageDraw.Draw(anh).text((rong / 2, 32), chu, font=f, fill=TRANG, anchor="mm")
    return LopPhu(anh, TRAI, VIDEO_Y + 24)


NHAN_DUNG = "일시정지"
NHAN_TUA = "◀◀ 다시 보기 0.5x"
__all__ = ["LopPhu", "phu_de_dan", "bong_thoai", "thoai_goc", "chu_hanh_dong", "tieng_dong", "nhan", "CAM"]
