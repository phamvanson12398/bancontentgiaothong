"""Dòng thời gian của video xuất: nối 3 clip, chèn dừng hình và đoạn tua chậm.

Mỗi "mảnh" là một đoạn liên tục:
- thuong: chạy bình thường src_a -> src_b
- dung:   đứng hình ở src_a trong 'giu' giây
- cham:   phát lại src_a -> src_b ở tốc độ 0.5
"""
from __future__ import annotations

from dataclasses import dataclass

TOC_DO_CHAM = 0.5


@dataclass
class Manh:
    clip: int          # vị trí clip 1..3
    loai: str          # thuong | dung | cham
    src_a: float
    src_b: float
    out_a: float = 0.0
    out_b: float = 0.0
    hieu_ung: dict | None = None

    def src(self, t_out: float) -> float:
        if self.loai == "dung":
            return self.src_a
        k = 1.0 if self.loai == "thuong" else TOC_DO_CHAM
        return min(self.src_b, self.src_a + (t_out - self.out_a) * k)


class DongThoiGian:
    def __init__(self, kich_ban: dict):
        self.manh: list[Manh] = []
        self.dau_clip: dict[int, float] = {}
        self.cuoi_clip: dict[int, float] = {}
        t = 0.0
        for cl in kich_ban["clip"]:
            v = cl["vi_tri"]
            s, e = cl["doan_cat"]
            chen = []  # (giây gốc, mảnh chèn)
            for h in cl.get("hieu_ung") or []:
                if h.get("loai") == "dung_hinh" and s <= h["t"] <= e:
                    chen.append((h["t"], 0, Manh(v, "dung", h["t"], h["t"], hieu_ung={**h, "giu": float(h.get("giu_giay") or 2)})))
                elif h.get("loai") == "tua_cham":
                    den = min(e, max(h.get("den") or h["t"], h["t"] + 1.0))
                    a = max(s, h["t"] - 1.0)
                    chen.append((den, 1, Manh(v, "cham", a, den, hieu_ung=h)))
            chen.sort(key=lambda x: (x[0], x[1]))
            self.dau_clip[v] = t
            vi_tri = s
            for moc, _, m in chen:
                if moc > vi_tri:
                    t = self._them(Manh(v, "thuong", vi_tri, moc), t)
                    vi_tri = moc
                t = self._them(m, t)
            if e > vi_tri:
                t = self._them(Manh(v, "thuong", vi_tri, e), t)
            self.cuoi_clip[v] = t
        self.tong = t

    def _them(self, m: Manh, t: float) -> float:
        do_dai = m.hieu_ung["giu"] if m.loai == "dung" else (m.src_b - m.src_a) / (1.0 if m.loai == "thuong" else TOC_DO_CHAM)
        m.out_a, m.out_b = t, t + do_dai
        self.manh.append(m)
        return m.out_b

    def tim(self, t_out: float) -> Manh:
        for m in self.manh:
            if m.out_a <= t_out < m.out_b:
                return m
        return self.manh[-1]

    def ra_ngoai(self, clip: int, t_src: float) -> float:
        """Giây gốc của clip -> giây trên video xuất (lần chạy đầu, không tính đoạn tua lại)."""
        for m in self.manh:
            if m.clip != clip:
                continue
            if m.loai == "dung" and abs(m.src_a - t_src) < 1e-6:
                return m.out_a
            if m.loai == "thuong" and m.src_a <= t_src <= m.src_b:
                return m.out_a + (t_src - m.src_a)
        ds = [m for m in self.manh if m.clip == clip]
        return ds[0].out_a if t_src < ds[0].src_a else ds[-1].out_b
