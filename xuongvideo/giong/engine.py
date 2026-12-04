"""Lớp đọc giọng. Mặc định OmniVoice trên card NVIDIA; thay engine khác chỉ cần viết lớp có cùng 3 hàm."""
from __future__ import annotations

from pathlib import Path

TAN_SO = 24000


class EngineGiong:
    tan_so = TAN_SO

    def doc_theo_mo_ta(self, chu: str, mo_ta: str, toc_do: float | None = None):
        raise NotImplementedError

    def doc_theo_giong(self, chu: str, ho_so: Path, toc_do: float | None = None):
        raise NotImplementedError

    def tao_ho_so(self, file_mau: Path, chu_mau: str, luu: Path) -> None:
        raise NotImplementedError


class OmniVoiceEngine(EngineGiong):
    def __init__(self, num_step: int = 32):
        import torch
        from omnivoice import OmniVoice

        thiet_bi = "cuda:0" if torch.cuda.is_available() else "cpu"
        kieu = torch.float16 if thiet_bi.startswith("cuda") else torch.float32
        self.model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=thiet_bi, dtype=kieu)
        self.num_step = num_step
        self._ho_so = {}

    def doc_theo_mo_ta(self, chu, mo_ta, toc_do=None):
        return self.model.generate(text=chu, instruct=mo_ta, speed=toc_do, num_step=self.num_step)[0]

    def doc_theo_giong(self, chu, ho_so, toc_do=None):
        from omnivoice import VoiceClonePrompt

        k = str(ho_so)
        if k not in self._ho_so:
            self._ho_so[k] = VoiceClonePrompt.load(k)
        return self.model.generate(text=chu, voice_clone_prompt=self._ho_so[k], speed=toc_do, num_step=self.num_step)[0]

    def tao_ho_so(self, file_mau, chu_mau, luu):
        self.model.create_voice_clone_prompt(ref_audio=str(file_mau), ref_text=chu_mau).save(str(luu))


def ghi_wav(duong: Path, am_thanh, tan_so: int = TAN_SO) -> float:
    """Ghi WAV 16-bit, trả độ dài (giây)."""
    import wave

    import numpy as np

    a = np.asarray(am_thanh, dtype="float32")
    a = np.clip(a, -1, 1)
    duong.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(duong), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(tan_so)
        w.writeframes((a * 32767).astype("<i2").tobytes())
    return len(a) / tan_so
