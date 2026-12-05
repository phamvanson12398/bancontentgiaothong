"""Tìm và bám theo vật trên hình (để khoanh đỏ, làm mờ biển số/mặt).

AI cho một hộp ước lượng ở một giây. Tool:
1. (nếu có cài ultralytics) chỉnh hộp cho khớp vật YOLO tìm được gần nhất;
2. bám theo vật bằng so khớp mẫu (OpenCV), mỗi 1/15 giây một lần.
Không tìm được thì giữ nguyên hộp cuối.
"""
from __future__ import annotations

import cv2
import numpy as np

BUOC = 1 / 15


def doc_khung(cap, t: float):
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000)
    ok, f = cap.read()
    return f if ok else None


def _yolo():
    try:
        from ultralytics import YOLO  # tùy chọn
    except ImportError:
        return None
    if not hasattr(_yolo, "m"):
        _yolo.m = YOLO("yolov8n.pt")
    return _yolo.m


def _iou(a, b) -> float:
    ax2, ay2, bx2, by2 = a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3]
    iw, ih = max(0, min(ax2, bx2) - max(a[0], b[0])), max(0, min(ay2, by2) - max(a[1], b[1]))
    inter = iw * ih
    return inter / (a[2] * a[3] + b[2] * b[3] - inter + 1e-9)


def chinh_bang_yolo(frame, hop_px):
    m = _yolo()
    if m is None:
        return hop_px
    try:
        kq = m(frame, verbose=False)[0]
        tot, best = hop_px, 0.3
        for x1, y1, x2, y2 in kq.boxes.xyxy.cpu().numpy():
            h = (int(x1), int(y1), int(x2 - x1), int(y2 - y1))
            i = _iou(hop_px, h)
            if i > best:
                tot, best = h, i
        return tot
    except Exception:
        return hop_px


def bam_theo(video: str, t0: float, t1: float, khung_tl: list[float], dung_yolo: bool = True) -> list[tuple[float, list[float]]]:
    """Trả [(giây, [x, y, rộng, cao] tỉ lệ 0-1)] từ t0 tới t1."""
    cap = cv2.VideoCapture(str(video))
    f = doc_khung(cap, t0)
    if f is None:
        cap.release()
        return [(t0, khung_tl)]
    h, w = f.shape[:2]
    x, y, bw, bh = (int(khung_tl[0] * w), int(khung_tl[1] * h), max(8, int(khung_tl[2] * w)), max(8, int(khung_tl[3] * h)))
    if dung_yolo:
        x, y, bw, bh = chinh_bang_yolo(f, (x, y, bw, bh))
    ds = [(t0, [x / w, y / h, bw / w, bh / h])]
    xam = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    mau = xam[max(0, y):y + bh, max(0, x):x + bw]
    t = t0 + BUOC
    buoc_cap = 0
    while t <= t1 and mau.size > 0:
        ok, f = cap.read()
        # đọc tuần tự tới đúng thời điểm (nhanh hơn tua)
        while ok and cap.get(cv2.CAP_PROP_POS_MSEC) / 1000 < t:
            ok, f = cap.read()
        if not ok:
            break
        xam = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        mx, my = bw, bh  # vùng tìm quanh vị trí cũ
        x0, y0 = max(0, x - mx), max(0, y - my)
        vung = xam[y0:min(h, y + bh + my), x0:min(w, x + bw + mx)]
        if vung.shape[0] >= mau.shape[0] and vung.shape[1] >= mau.shape[1]:
            r = cv2.matchTemplate(vung, mau, cv2.TM_CCOEFF_NORMED)
            _, diem, _, (dx, dy) = cv2.minMaxLoc(r)
            if diem > 0.45:
                x, y = x0 + dx, y0 + dy
                buoc_cap += 1
                if buoc_cap % 10 == 0 and diem > 0.7:  # cập nhật mẫu khi vật đổi dáng
                    mau = xam[y:y + bh, x:x + bw]
        ds.append((round(t, 3), [x / w, y / h, bw / w, bh / h]))
        t += BUOC
    cap.release()
    return ds


def hop_tai(duong: list[tuple[float, list[float]]], t: float):
    """Hộp ở giây t (lấy điểm gần nhất phía trước)."""
    if not duong:
        return None
    tot = duong[0][1]
    for tt, hop in duong:
        if tt > t + 1e-6:
            break
        tot = hop
    return tot


_MAT = None


def tim_mat(frame) -> list[tuple[int, int, int, int]]:
    global _MAT
    if _MAT is None:
        _MAT = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    xam = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return [tuple(map(int, r)) for r in _MAT.detectMultiScale(xam, 1.15, 6, minSize=(24, 24))]


def lam_mo(frame, hop_px, do_manh: int = 0, dai: bool = False) -> None:
    """Làm mờ mịn (Gaussian) một vùng, sửa tại chỗ. Mép vùng được làm mềm để không lộ khối."""
    h, w = frame.shape[:2]
    x, y, bw, bh = hop_px
    pad = int(max(bw, bh) * 0.15)
    x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(w, x + bw + pad), min(h, y + bh + pad)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    vung = frame[y0:y1, x0:x1]
    k = do_manh or (max(x1 - x0, y1 - y0) // 3) | 1
    mo = cv2.GaussianBlur(vung, (k, k), 0)
    mat_na = np.zeros(vung.shape[:2], np.float32)
    if dai:  # dải che chữ: phủ kín chiều ngang, chỉ làm mềm mép trên/dưới
        cao = y1 - y0
        cot = np.zeros(cao, np.float32)
        cot[pad // 2: max(pad // 2 + 1, cao - pad // 2)] = 1.0
        cot = cv2.GaussianBlur(cot.reshape(-1, 1), (0, 0), max(2, pad / 3)).ravel()
        mat_na[:] = cot[:, None]
    else:
        cv2.ellipse(mat_na, ((x1 - x0) // 2, (y1 - y0) // 2), ((x1 - x0) // 2, (y1 - y0) // 2), 0, 0, 360, 1.0, -1)
        mat_na = cv2.GaussianBlur(mat_na, (0, 0), max(2, pad / 2))
    mat_na = mat_na[..., None]
    frame[y0:y1, x0:x1] = (vung * (1 - mat_na) + mo * mat_na).astype(np.uint8)
