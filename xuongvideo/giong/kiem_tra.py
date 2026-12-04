"""Whisper nghe lại câu vừa đọc, so với chữ trong kịch bản (tỷ lệ sai ký tự - CER)."""
from __future__ import annotations

import re
from pathlib import Path


def chi_hangul(s: str) -> str:
    return "".join(re.findall(r"[가-힣]", re.sub(r"\[[^\]]*\]", "", s or "")))


def cer(goc: str, nghe: str) -> float:
    a, b = chi_hangul(goc), chi_hangul(nghe)
    if not a:
        return 0.0
    truoc = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        hien = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            hien[j] = min(truoc[j] + 1, hien[j - 1] + 1, truoc[j - 1] + (ca != cb))
        truoc = hien
    return truoc[-1] / len(a)


class NgheWhisper:
    def __init__(self, cfg_pt: dict):
        from ..media.loi_thoai import _mo_hinh

        self.m = _mo_hinh(cfg_pt.get("whisper_model", "large-v3"), cfg_pt.get("whisper_thiet_bi", "auto"))

    def __call__(self, wav: Path) -> str:
        doan, _ = self.m.transcribe(str(wav), language="ko", beam_size=5)
        return " ".join(d.text.strip() for d in doan)
