"""Nghe lời thoại bằng faster-whisper trên máy (không tốn token AI). Kết quả lưu loi_thoai.json."""
from __future__ import annotations

import json
from pathlib import Path

_MO_HINH = {}


def _mo_hinh(ten: str, thiet_bi: str):
    from faster_whisper import WhisperModel

    khoa = (ten, thiet_bi)
    if khoa in _MO_HINH:
        return _MO_HINH[khoa]
    cac_cach = [("cuda", "float16"), ("cpu", "int8")] if thiet_bi == "auto" else [(thiet_bi, "float16" if thiet_bi == "cuda" else "int8")]
    loi = None
    for tb, kieu in cac_cach:
        try:
            m = WhisperModel(ten if tb == "cuda" else (ten if thiet_bi == "cpu" else "small"), device=tb, compute_type=kieu)
            _MO_HINH[khoa] = m
            return m
        except Exception as e:  # thiếu CUDA thì chuyển sang CPU với model nhỏ
            loi = e
    raise RuntimeError(f"Không mở được Whisper: {loi}")


def nghe(video: str | Path, thu_muc: Path, cfg_pt: dict) -> dict:
    out = thu_muc / "loi_thoai.json"
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    try:
        m = _mo_hinh(cfg_pt.get("whisper_model", "large-v3"), cfg_pt.get("whisper_thiet_bi", "auto"))
        doan, info = m.transcribe(str(video), vad_filter=True, beam_size=5)
        ds = [{"t": round(d.start, 1), "den": round(d.end, 1), "chu": d.text.strip()} for d in doan if d.no_speech_prob < 0.6]
        kq = {"ngon_ngu": info.language, "doan": ds}
    except ImportError:
        kq = {"ngon_ngu": None, "doan": [], "ghi_chu": "chưa cài faster-whisper"}
    except Exception as e:  # Whisper hỏng thì vẫn phân tích bằng hình, ghi lại lý do
        kq = {"ngon_ngu": None, "doan": [], "ghi_chu": f"Whisper lỗi: {str(e)[:200]}"}
    out.write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")
    return kq


def rut_gon(kq: dict, toi_da_ky_tu: int) -> str:
    """Lời thoại dạng '[12.3s] câu...', cắt cho vừa ngân sách."""
    dong = [f"[{d['t']}s] {d['chu']}" for d in kq.get("doan", []) if d["chu"]]
    s = "\n".join(dong)
    return s if len(s) <= toi_da_ky_tu else s[:toi_da_ky_tu] + " …"
