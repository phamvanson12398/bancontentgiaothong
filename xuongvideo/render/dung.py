"""Giai đoạn 5: dựng video 9:16 từ kịch bản đã duyệt và giọng đã đọc, xuất MP4 + thư mục cho CapCut."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

from .. import kich_ban as kb_mod
from ..db import CSDL, DA_DUNG, bay_gio
from ..pause import CongTacDung
from . import lop_phu as lp
from .am_thanh import TronAm, doc_am_goc, doc_nhac, doc_wav, SR
from .bo_cuc import H, VIDEO_S, VIDEO_Y, W, nen_tinh
from .dong_thoi_gian import DongThoiGian
from .theo_doi import bam_theo, hop_tai, lam_mo, tim_mat

DO_BGR = (46, 29, 225)
TG_BONG = 2.5
TG_TIENG_DONG = 1.2
TG_CHUYEN = 0.25


class DocKhung:
    """Đọc khung hình theo giây; đọc tuần tự khi có thể, chỉ tua khi lùi hoặc nhảy xa."""

    def __init__(self, video: str):
        self.cap = cv2.VideoCapture(str(video))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.chi_so, self.cuoi = -1, None

    def lay(self, t: float):
        dich = max(0, int(round(t * self.fps)))
        if dich == self.chi_so and self.cuoi is not None:
            return self.cuoi
        if dich < self.chi_so or dich > self.chi_so + self.fps:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, dich)
            self.chi_so = dich - 1
        while self.chi_so < dich:
            ok, f = self.cap.read()
            if not ok:
                break
            self.chi_so += 1
            self.cuoi = f
        if self.cuoi is None:
            self.cuoi = np.zeros((max(self.h, 2), max(self.w, 2), 3), np.uint8)
        return self.cuoi


def _noi_suy(diem: list[tuple[float, float]], t: float) -> float:
    if not diem:
        return 0.5
    if t <= diem[0][0]:
        return diem[0][1]
    for (t0, x0), (t1, x1) in zip(diem, diem[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            k = k * k * (3 - 2 * k)  # lia mượt
            return x0 + (x1 - x0) * k
    return diem[-1][1]


def _phong_to(anh: np.ndarray, z: float, cx: float, cy: float) -> np.ndarray:
    if z <= 1.001:
        return anh
    s = anh.shape[0]
    c = s / z
    x0 = min(max(0, cx - c / 2), s - c)
    y0 = min(max(0, cy - c / 2), s - c)
    return cv2.resize(anh[int(y0):int(y0 + c), int(x0):int(x0 + c)], (s, s), interpolation=cv2.INTER_LINEAR)


def _vong_cham(anh, tam, truc):
    pts = cv2.ellipse2Poly(tam, truc, 0, 0, 360, 6)
    for i in range(0, len(pts) - 1, 2):
        cv2.line(anh, tuple(map(int, pts[i])), tuple(map(int, pts[i + 1])), DO_BGR, 8, cv2.LINE_AA)


class Dung:
    def __init__(self, csdl: CSDL, cfg: dict, kb_id: int, ct: CongTacDung, bao=print):
        self.csdl, self.cfg, self.kb_id, self.ct, self.bao = csdl, cfg, kb_id, ct, bao
        self.d = kb_mod.lay(csdl, kb_id)
        self.dtg = DongThoiGian(self.d)
        self.fps = cfg["dung"]["fps"]
        goc = Path(cfg["chung"]["thu_muc_du_lieu"])
        f_giong = goc / "giong_doc" / f"kb_{kb_id}" / "ket_qua.json"
        self.giong = json.loads(f_giong.read_text(encoding="utf-8")) if f_giong.exists() else {}
        self.out_dir = goc / "xuat" / f"video_kb_{kb_id}"
        self.clip = {}
        for cl in self.d["clip"]:
            c = csdl.lay_clip(cl["clip_id"])
            r = DocKhung(c["file_video"])
            nguon = f"출처: {c['nen_tang']} / {c['nguoi_dang'] or '-'}"
            self.clip[cl["vi_tri"]] = {
                "kb": cl, "row": c, "doc": r, "nen": cv2.cvtColor(np.asarray(nen_tinh(self.d["tieu_de"], nguon)), cv2.COLOR_RGB2BGR),
                "pan": sorted((k["t"], k["x"]) for k in (csdl.lay_phan_tich(c["id"], "B") or {}).get("khung_cat", []) if "t" in k and "x" in k),
            }
        self._chuan_bi_vat()
        self._chuan_bi_su_kien()

    # ---------- vật cần khoanh / làm mờ ----------
    def _chuan_bi_vat(self):
        self.khoanh, self.mo, self.dung_vat = [], [], {}
        for v, ci in self.clip.items():
            video = ci["row"]["file_video"]
            for h in ci["kb"].get("hieu_ung") or []:
                if not h.get("khung"):
                    continue
                if h["loai"] == "khoanh":
                    den = max(h.get("den") or h["t"], h["t"] + 1.5)
                    self.khoanh.append({"clip": v, "t": h["t"], "den": den, "duong": bam_theo(video, h["t"], den, h["khung"]),
                                        "out": self.dtg.ra_ngoai(v, h["t"])})
                elif h["loai"] == "dung_hinh":
                    self.dung_vat[(v, round(h["t"], 3))] = h["khung"]
            b = self.csdl.lay_phan_tich(ci["row"]["id"], "B") or {}
            for m in b.get("che_mo") or []:
                den = max(m.get("den") or m["t"], m["t"] + 0.5)
                if m["loai"] == "chu_nuoc_ngoai":
                    hop = m.get("khung") or [0.0, 0.8, 1.0, 0.2]  # không có hộp: làm mờ dải dưới
                    self.mo.append({"clip": v, "t": m["t"], "den": den, "duong": [(m["t"], hop)], "dai": True})
                elif m.get("khung"):
                    self.mo.append({"clip": v, "t": m["t"], "den": den, "duong": bam_theo(video, m["t"], den, m["khung"], dung_yolo=False)})
                else:
                    self.bao(f"  Clip {v}: không có vị trí để làm mờ '{m.get('vat', m['loai'])}' lúc {m['t']}s, bạn kiểm tra lại")

    # ---------- chữ, giọng, tiếng hiệu ứng theo giây xuất ----------
    def _chuan_bi_su_kien(self):
        self.lop = []  # (bắt đầu, kết thúc, LopPhu, kiểu)
        self.dan = []  # (bắt đầu, file wav)
        self.tieng = []  # (giây, tên, hệ số)
        mau_ben = {}
        for v, ci in self.clip.items():
            for c in ci["kb"]["cau"]:
                t0 = self.dtg.ra_ngoai(v, c["t"])
                if c["loai"] == "dan" or (c.get("giong") and c["loai"] != "thoai_goc"):
                    r = self.giong.get(c["so"])
                    dd = r["do_dai"] if r else max(1.0, kb_mod.am_tiet(c["ko"]) / self.cfg["kich_ban"]["am_tiet_moi_giay"])
                    if r and Path(r["file"]).exists():
                        self.dan.append((t0, r["file"]))
                    chu = c["ko"].replace("[laughter]", "").strip()
                    if chu:
                        self.lop.append((t0, t0 + dd + 0.15, lp.phu_de_dan(chu), "pop0"))
                elif c["loai"] == "bong_thoai":
                    ben = c.get("ben") or "?"
                    so = mau_ben.setdefault(ben, len(mau_ben))
                    self.lop.append((t0, t0 + TG_BONG, lp.bong_thoai(c["ko"], ben, so, so % 2 == 0, bool(c.get("suy_doan"))), "pop"))
                    self.tieng.append((t0, "pop", 0.5))
                elif c["loai"] == "thoai_goc":
                    self.lop.append((t0, t0 + TG_BONG, lp.thoai_goc(c["ko"]), "pop0"))
                elif c["loai"] == "chu_hanh_dong":
                    self.lop.append((t0, t0 + TG_BONG, lp.chu_hanh_dong(c["ko"]), "pop"))
                elif c["loai"] == "tieng_dong":
                    self.lop.append((t0, t0 + TG_TIENG_DONG, lp.tieng_dong(c["ko"]), "pop"))
                    self.tieng.append((t0, "pop", 0.8))
        for k in self.khoanh:
            self.tieng.append((k["out"], "pop", 0.9))
        for m in self.dtg.manh:
            if m.loai == "dung":
                self.tieng.append((m.out_a, "chup", 1.0))
            elif m.loai == "cham":
                self.tieng.append((m.out_a, "tua", 1.0))
        for v in (2, 3):
            if v in self.dtg.dau_clip:
                self.tieng.append((self.dtg.dau_clip[v] - 0.22, "whoosh", 1.0))

    # ---------- âm thanh ----------
    def dung_am_thanh(self, duong: Path, den: float | None = None) -> None:
        tong = den or self.dtg.tong
        tron = TronAm(tong)
        am_goc = {v: doc_am_goc(ci["row"]["file_video"]) for v, ci in self.clip.items()}
        for m in self.dtg.manh:
            if m.loai != "thuong":
                continue  # dừng hình và tua chậm: tắt tiếng gốc, chỉ còn lời dẫn và tiếng hiệu ứng
            a = am_goc[m.clip]
            tron.them_goc(a[int(m.src_a * SR):int(m.src_b * SR)], m.out_a)
        for t0, f in self.dan:
            tron.them_dan(doc_wav(f), t0)
        for t0, ten, k in self.tieng:
            tron.them_tieng(ten, t0, k)
        d = self.cfg["dung"]
        am = tron.tron(d["am_luong_goc_khi_doc"], doc_nhac(d.get("nhac_nen", "")), d["am_luong_nhac"])
        TronAm.ghi(duong, am[: int(tong * SR)])

    # ---------- hình ----------
    def _khung_vuong(self, v: int, ts: float, frame: np.ndarray):
        h, w = frame.shape[:2]
        canh = min(w, h)
        if w >= h:
            cx = _noi_suy(self.clip[v]["pan"], ts) * w
            trai, tren = int(min(max(0, cx - canh / 2), w - canh)), 0
        else:
            trai, tren = 0, (h - canh) // 2
        return trai, tren, canh

    def ve_khung(self, T: float) -> np.ndarray:
        m = self.dtg.tim(T)
        v = m.clip
        ci = self.clip[v]
        ts = m.src(T)
        f = ci["doc"].lay(ts).copy()
        h, w = f.shape[:2]
        for mo in self.mo:
            if mo["clip"] == v and mo["t"] <= ts <= mo["den"]:
                x, y, bw, bh = hop_tai(mo["duong"], ts)
                lam_mo(f, (int(x * w), int(y * h), int(bw * w), int(bh * h)), 51 if mo.get("dai") else 0, bool(mo.get("dai")))
        if self.cfg["dung"].get("tu_dong_lam_mo_mat"):
            for hop in tim_mat(f):
                lam_mo(f, hop)
        trai, tren, canh = self._khung_vuong(v, ts, f)
        ti = VIDEO_S / canh
        vuong = cv2.resize(f[tren:tren + canh, trai:trai + canh], (VIDEO_S, VIDEO_S), interpolation=cv2.INTER_AREA)

        def doi(hop):  # hộp tỉ lệ trên khung gốc -> tọa độ trên khung vuông 1080
            x, y, bw, bh = hop
            return ((x + bw / 2) * w - trai) * ti, ((y + bh / 2) * h - tren) * ti, bw * w * ti / 2, bh * h * ti / 2

        if m.loai != "dung":
            for k in self.khoanh:
                if k["clip"] == v and k["t"] <= ts <= k["den"]:
                    cx, cy, ax, ay = doi(hop_tai(k["duong"], ts))
                    dt = T - k["out"] if m.loai == "thuong" else 1.0
                    s = min(1.0, max(0.05, dt / 0.15)) * (1 + 0.2 * max(0.0, 1 - dt / 0.3))
                    truc = (int(max(40, ax * 1.35) * s), int(max(40, ay * 1.35) * s))
                    cv2.ellipse(vuong, (int(cx), int(cy)), truc, 0, 0, 360, DO_BGR, 8, cv2.LINE_AA)
                    if dt > 0.15:
                        dau = (int(cx - truc[0] * 0.75), int(cy - truc[1] * 0.75))
                        cv2.arrowedLine(vuong, (dau[0] - 110, dau[1] - 110), dau, DO_BGR, 8, cv2.LINE_AA, tipLength=0.3)
        z, zx, zy = 1.0, VIDEO_S / 2, VIDEO_S / 2
        if m.loai == "dung":
            dt = T - m.out_a
            hop = self.dung_vat.get((v, round(m.src_a, 3)))
            if hop:
                cx, cy, ax, ay = doi(hop)
                _vong_cham(vuong, (int(cx), int(cy)), (int(max(45, ax * 1.4)), int(max(45, ay * 1.4))))
                zx, zy = cx, cy
                z_max = 1.8
            else:
                z_max = 1.3
            k = min(1.0, dt / 0.35)
            z = 1 + (z_max - 1) * (k * k * (3 - 2 * k))
        # chuyển clip: phóng nhanh ở cuối clip trước và đầu clip sau
        dau, cuoi = self.dtg.dau_clip[v], self.dtg.cuoi_clip[v]
        if v > 1 and T - dau < TG_CHUYEN:
            z *= 1 + 0.15 * (1 - (T - dau) / TG_CHUYEN)
        elif v < 3 and cuoi - T < TG_CHUYEN:
            z *= 1 + 0.15 * (1 - (cuoi - T) / TG_CHUYEN)
        vuong = _phong_to(vuong, z, zx, zy)
        if m.loai == "dung" and T - m.out_a < 0.15:  # chớp trắng
            a = 0.8 * (1 - (T - m.out_a) / 0.15)
            vuong = (vuong.astype(np.float32) * (1 - a) + 255 * a).astype(np.uint8)
        khung = ci["nen"].copy()
        khung[VIDEO_Y:VIDEO_Y + VIDEO_S] = vuong
        for t0, t1, lop, kieu in self.lop:
            if t0 <= T < t1:
                dt = T - t0
                s = 1.0 if kieu == "pop0" else min(1.0, 0.6 + dt / 0.12 * 0.5)
                lop.dan(khung, min(1.0, dt / 0.08) if kieu == "pop0" else 1.0, s)
        if m.loai == "dung":
            lp.nhan(lp.NHAN_DUNG).dan(khung)
        elif m.loai == "cham":
            lp.nhan(lp.NHAN_TUA, (20, 20, 20)).dan(khung)
        return khung

    def xuat(self, den: float | None = None) -> Path:
        self.ct.kiem_tra()
        self.out_dir.mkdir(parents=True, exist_ok=True)
        tong = min(self.dtg.tong, den) if den else self.dtg.tong
        f_am = self.out_dir / "am_thanh.wav"
        self.bao(f"Dựng âm thanh ({tong:.0f} giây)...")
        self.dung_am_thanh(f_am, tong)
        out = self.out_dir / ("xem_thu.mp4" if den else "video.mp4")
        d = self.cfg["dung"]
        lenh = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(self.fps), "-i", "-",
                "-i", str(f_am), "-filter:a", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "2",
                "-c:v", "libx264", "-preset", d["preset"], "-crf", str(d["crf"]), "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)]
        p = subprocess.Popen(lenh, stdin=subprocess.PIPE)
        n = int(math.ceil(tong * self.fps))
        self.bao(f"Dựng hình: {n} khung...")
        try:
            for i in range(n):
                if i % (self.fps * 10) == 0:
                    self.ct.kiem_tra()
                    self.bao(f"  {i / n:.0%}")
                p.stdin.write(self.ve_khung(i / self.fps).tobytes())
        except BaseException:
            p.kill()
            raise
        p.stdin.close()
        if p.wait() != 0:
            raise RuntimeError("FFmpeg ghép video lỗi")
        if not den:
            self._thu_muc_capcut()
            self._ghi_da_dung(out)
        return out

    # ---------- thư mục cho CapCut + caption ----------
    def _thu_muc_capcut(self) -> None:
        cc = self.out_dir / "capcut"
        (cc / "giong").mkdir(parents=True, exist_ok=True)
        srt, so = [], 1
        for t0, f in sorted(self.dan):
            shutil.copy(f, cc / "giong" / Path(f).name)
        for v, ci in self.clip.items():
            for c in ci["kb"]["cau"]:
                if c["loai"] != "dan":
                    continue
                t0 = self.dtg.ra_ngoai(v, c["t"])
                r = self.giong.get(c["so"])
                t1 = t0 + (r["do_dai"] if r else 2.0)
                srt.append(f"{so}\n{_srt(t0)} --> {_srt(t1)}\n{c['ko']}\n")
                so += 1
            s, e = ci["kb"]["doan_cat"]
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-to", str(e), "-i", ci["row"]["file_video"],
                            "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", str(cc / f"clip_{v}.mp4")])
        (cc / "loi_dan.srt").write_text("\n".join(srt), encoding="utf-8")
        nguon = [f"- Clip {v}: {ci['row']['url']} · {ci['row']['nguoi_dang']} · nhãn {ci['row']['nhan']}" for v, ci in self.clip.items()]
        (self.out_dir / "caption.txt").write_text(
            f"{self.d.get('caption', '')}\n\n{' '.join(self.d.get('hashtag') or [])}\n\nNguồn (không đăng, để bạn lưu):\n" + "\n".join(nguon),
            encoding="utf-8")

    def _ghi_da_dung(self, out: Path) -> None:
        for ci in self.clip.values():
            self.csdl.sua_clip(ci["row"]["id"], trang_thai=DA_DUNG)
        r = self.csdl.conn.execute("SELECT bo_ba_id FROM kich_ban WHERE id=?", (self.kb_id,)).fetchone()
        self.csdl.conn.execute("UPDATE bo_ba SET trang_thai='da_xuat' WHERE id=?", (r[0],))
        self.csdl.conn.execute("INSERT INTO video (kich_ban_id, file, do_dai, tao_luc) VALUES (?,?,?,?)",
                               (self.kb_id, str(out), self.dtg.tong, bay_gio()))
        self.csdl.conn.commit()


def _srt(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
