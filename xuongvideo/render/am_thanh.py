"""Âm thanh: tiếng gốc (hạ xuống khi có lời dẫn), lời dẫn, tiếng hiệu ứng, nhạc nền.

Tiếng hiệu ứng (pop, chụp ảnh, whoosh, tua) được tổng hợp bằng code, không cần file và không lo bản quyền.
Chuẩn hóa âm lượng (-14 LUFS cho TikTok) làm ở bước ghép bằng FFmpeg.
"""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000


def doc_am_goc(video: str | Path) -> np.ndarray:
    """Tiếng gốc của clip, mono 48 kHz. Clip không có tiếng thì trả mảng rỗng."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy() if p.returncode == 0 else np.zeros(0, np.float32)


def doc_wav(duong: str | Path) -> np.ndarray:
    with wave.open(str(duong), "rb") as w:
        sr, n, kenh, rong = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768 if rong == 2 else np.frombuffer(raw, np.uint8).astype(np.float32) / 128 - 1
    if kenh > 1:
        a = a.reshape(-1, kenh).mean(axis=1)
    if sr != SR:
        a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype(np.float32)
    return a


def _bao(n: int, tan_cong: float, tan_lui: float) -> np.ndarray:
    t = np.arange(n) / SR
    return (1 - np.exp(-t / max(tan_cong, 1e-4))) * np.exp(-t / tan_lui)


def am_pop(do_dai=0.09) -> np.ndarray:
    n = int(SR * do_dai)
    t = np.arange(n) / SR
    f = np.linspace(950, 320, n)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _bao(n, 0.002, 0.025) * 0.6).astype(np.float32)


def am_chup() -> np.ndarray:
    rng = np.random.default_rng(1)
    a = np.zeros(int(SR * 0.16), np.float32)
    for bat_dau in (0.0, 0.07):
        n = int(SR * 0.05)
        i = int(SR * bat_dau)
        a[i:i + n] += (rng.standard_normal(n) * _bao(n, 0.0005, 0.012) * 0.5).astype(np.float32)
    return a


def am_whoosh(do_dai=0.45) -> np.ndarray:
    rng = np.random.default_rng(2)
    n = int(SR * do_dai)
    tieng = rng.standard_normal(n).astype(np.float32)
    t = np.linspace(0, 1, n)
    out, y = np.zeros(n, np.float32), 0.0
    for i in range(n):  # lọc thông thấp có tần số cắt lên rồi xuống
        k = 0.02 + 0.25 * np.sin(np.pi * t[i])
        y += k * (tieng[i] - y)
        out[i] = y
    return out * np.sin(np.pi * t).astype(np.float32) ** 2 * 1.2


def am_tua(do_dai=0.4) -> np.ndarray:
    n = int(SR * do_dai)
    f = np.linspace(2200, 400, n) * (1 + 0.3 * np.sin(np.linspace(0, 40, n)))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 * np.hanning(n)).astype(np.float32)


TIENG = {"pop": am_pop, "chup": am_chup, "whoosh": am_whoosh, "tua": am_tua}


class TronAm:
    def __init__(self, tong_giay: float):
        n = int(tong_giay * SR) + SR
        self.goc = np.zeros(n, np.float32)
        self.dan = np.zeros(n, np.float32)
        self.hieu_ung = np.zeros(n, np.float32)

    @staticmethod
    def _cong(dich: np.ndarray, am: np.ndarray, t: float, he_so: float = 1.0) -> None:
        i = int(t * SR)
        if i >= len(dich) or len(am) == 0:
            return
        j = min(len(dich), i + len(am))
        dich[max(0, i):j] += am[max(0, -i):j - i] * he_so

    def them_goc(self, am: np.ndarray, t_out: float) -> None:
        self._cong(self.goc, am, t_out)

    def them_dan(self, am: np.ndarray, t_out: float) -> None:
        self._cong(self.dan, am, t_out)

    def them_tieng(self, ten: str, t_out: float, he_so: float = 1.0) -> None:
        self._cong(self.hieu_ung, TIENG[ten](), t_out, he_so)

    def tron(self, am_luong_goc_khi_doc: float = 0.2, nhac: np.ndarray | None = None, am_luong_nhac: float = 0.12) -> np.ndarray:
        # Hạ tiếng gốc (và nhạc) khi có lời dẫn; chuyển mượt trong khoảng 0,15 giây
        co_dan = (np.abs(self.dan) > 1e-4).astype(np.float32)
        cua_so = int(0.25 * SR)
        co_dan = np.convolve(co_dan, np.ones(cua_so) / cua_so, mode="same") > 0.02
        muc = np.where(co_dan, am_luong_goc_khi_doc, 1.0).astype(np.float32)
        muc = np.convolve(muc, np.ones(int(0.15 * SR)) / int(0.15 * SR), mode="same").astype(np.float32)
        out = self.goc * muc + self.dan + self.hieu_ung
        if nhac is not None and len(nhac):
            lap = np.resize(nhac, len(out))
            out += lap * am_luong_nhac * (0.5 + 0.5 * (muc - am_luong_goc_khi_doc) / max(1e-6, 1 - am_luong_goc_khi_doc))
        dinh = np.max(np.abs(out)) if len(out) else 0
        return out / dinh * 0.95 if dinh > 1 else out

    @staticmethod
    def ghi(duong: Path, am: np.ndarray) -> None:
        with wave.open(str(duong), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(am, -1, 1) * 32767).astype("<i2").tobytes())


def doc_nhac(duong: str) -> np.ndarray | None:
    if not duong or not Path(duong).exists():
        return None
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", duong, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy() if p.returncode == 0 else None
