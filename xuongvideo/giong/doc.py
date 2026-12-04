"""Giai đoạn 4: tạo giọng kênh / dàn diễn viên và đọc kịch bản từng câu.

- Mỗi câu đọc riêng, Whisper nghe lại; sai nhiều thì đọc lại (tối đa N lần).
- Câu dài hơn chỗ trống: tăng tốc tối đa 15%; vẫn dài thì nhờ AI rút gọn câu (chỉ gửi câu đó) rồi đọc lại.
- Kết quả từng câu lưu ngay; chạy lại thì bỏ qua câu đã xong (nếu chữ không đổi).
"""
from __future__ import annotations

import json
from pathlib import Path

from ..db import CSDL
from ..pause import CongTacDung
from .engine import EngineGiong, ghi_wav
from .kiem_tra import cer


def thu_muc_giong(cfg) -> Path:
    return Path(cfg["chung"]["thu_muc_du_lieu"]) / "giong"


def ho_so(cfg, ten: str) -> Path:
    return thu_muc_giong(cfg) / f"{ten}.pt"


def tao_mau(cfg, engine: EngineGiong, nghe, ten: str, so: int = 4, bao=print) -> list[dict]:
    """Tạo vài bản đọc thử theo mô tả, Whisper chấm, để người dùng nghe và chọn."""
    mo_ta = cfg["giong"]["mo_ta"][ten]
    chu = cfg["giong"]["cau_mau"]
    ds = []
    for i in range(1, so + 1):
        f = thu_muc_giong(cfg) / "mau" / f"{ten}_{i}.wav"
        dd = ghi_wav(f, engine.doc_theo_mo_ta(chu, mo_ta), engine.tan_so)
        sai = cer(chu, nghe(f)) if nghe else None
        ds.append({"so": i, "file": str(f), "do_dai": round(dd, 2), "cer": sai})
        bao(f"  Mẫu {i}: {f}  ({dd:.1f}s" + (f", sai {sai:.0%}" if sai is not None else "") + ")" +
            ("  <- Whisper nghe sai nhiều, nên bỏ" if sai is not None and sai > cfg["giong"]["cer_toi_da"] else ""))
    return ds


def chon_mau(cfg, engine: EngineGiong, ten: str, so: int) -> Path:
    f = thu_muc_giong(cfg) / "mau" / f"{ten}_{so}.wav"
    if not f.exists():
        raise FileNotFoundError(f"Chưa có mẫu {f}")
    out = ho_so(cfg, ten)
    engine.tao_ho_so(f, cfg["giong"]["cau_mau"], out)
    return out


def cho_trong(cl: dict) -> dict[str, float]:
    """Thời gian có cho mỗi câu đọc: tới câu đọc / bóng thoại kế tiếp (hoặc hết đoạn), cộng thời gian dừng hình ở giữa."""
    s, e = cl["doan_cat"]
    su_kien = sorted([c for c in cl["cau"] if c.get("giong") or c["loai"] == "bong_thoai"], key=lambda c: c["t"])
    dung = [(h["t"], h.get("giu_giay") or 0) for h in cl.get("hieu_ung") or [] if h.get("loai") == "dung_hinh"]
    kq = {}
    for i, c in enumerate(su_kien):
        if not c.get("giong") or c["loai"] == "thoai_goc":
            continue
        ket = su_kien[i + 1]["t"] if i + 1 < len(su_kien) else e
        cong = sum(g for t, g in dung if c["t"] <= t < ket)
        kq[c["so"]] = max(0.8, ket - c["t"] + cong)
    return kq


def doc_kich_ban(csdl: CSDL, cfg: dict, kb_id: int, engine: EngineGiong, nghe, ct: CongTacDung,
                 rut_gon=None, bao=print) -> dict:
    """rut_gon(so, cho_giay) -> câu mới (dict) hoặc None: thường là AI sửa câu."""
    from .. import kich_ban

    g = cfg["giong"]
    out_dir = Path(cfg["chung"]["thu_muc_du_lieu"]) / "giong_doc" / f"kb_{kb_id}"
    out_dir.mkdir(parents=True, exist_ok=True)
    f_kq = out_dir / "ket_qua.json"
    ket_qua = json.loads(f_kq.read_text(encoding="utf-8")) if f_kq.exists() else {}
    d = kich_ban.lay(csdl, kb_id)
    dem = {"xong": 0, "can_kiem_tra": 0, "bo_qua": 0}

    for cl in d["clip"]:
        cho = cho_trong(cl)
        for c in cl["cau"]:
            if c["so"] not in cho:
                continue
            ct.kiem_tra()  # AI hết lượt ở nơi khác thì dừng cả đọc giọng
            cu = ket_qua.get(c["so"])
            if cu and cu.get("ko") == c["ko"] and Path(cu["file"]).exists():
                dem["bo_qua"] += 1
                continue
            r = _doc_mot_cau(cfg, engine, nghe, c, cho[c["so"]], out_dir, rut_gon, bao)
            ket_qua[c["so"]] = r
            f_kq.write_text(json.dumps(ket_qua, ensure_ascii=False, indent=1), encoding="utf-8")
            if r["van_de"]:
                dem["can_kiem_tra"] += 1
                bao(f"  {c['so']}: {r['van_de']}")
            else:
                dem["xong"] += 1
                bao(f"  {c['so']}: {r['do_dai']:.1f}s / chỗ trống {r['cho_trong']:.1f}s" + (f", tốc độ x{r['toc_do']}" if r['toc_do'] != 1 else ""))
            if r.get("ko") != c["ko"]:  # câu đã được rút gọn
                d = kich_ban.lay(csdl, kb_id)
    return dem


def _tao(engine, cfg, c, toc_do):
    ten = c["giong"]
    hs = ho_so(cfg, ten)
    chu = c["ko"]
    if hs.exists():
        return engine.doc_theo_giong(chu, hs, toc_do), True
    return engine.doc_theo_mo_ta(chu, cfg["giong"]["mo_ta"].get(ten, "male, young adult, moderate pitch"), toc_do), False


def _doc_mot_cau(cfg, engine, nghe, c, cho_giay, out_dir: Path, rut_gon, bao) -> dict:
    g = cfg["giong"]
    f = out_dir / f"{c['so']}.wav"
    lan_rut = 0
    while True:
        toc_do = None
        tot = None
        for lan in range(g["so_lan_doc_lai"]):
            am, co_ho_so = _tao(engine, cfg, c, toc_do)
            dd = len(am) / engine.tan_so
            if dd > cho_giay and toc_do is None:
                can = dd / cho_giay
                if can <= g["toc_do_toi_da"]:
                    toc_do = round(can + 0.01, 2)
                    am, co_ho_so = _tao(engine, cfg, c, toc_do)
                    dd = len(am) / engine.tan_so
            ghi_wav(f, am, engine.tan_so)
            sai = cer(c["ko"], nghe(f)) if nghe else 0.0
            if tot is None or sai < tot[1]:
                tot = (dd, sai, toc_do)
                f_tot = f.with_suffix(".tot.wav")
                f.replace(f_tot)
            if sai <= g["cer_toi_da"]:
                break
        f_tot.replace(f)
        dd, sai, toc_do = tot
        van_de = []
        if sai > g["cer_toi_da"]:
            van_de.append(f"Whisper nghe sai {sai:.0%} sau {g['so_lan_doc_lai']} lần đọc, bạn nghe lại")
        if not co_ho_so:
            van_de.append(f"chưa có hồ sơ giọng '{c['giong']}', đang đọc theo mô tả")
        qua_dai = dd > cho_giay * 1.02
        if qua_dai and rut_gon and lan_rut < 2:
            moi = rut_gon(c["so"], cho_giay)
            if moi:
                bao(f"  {c['so']}: dài {dd:.1f}s > {cho_giay:.1f}s, AI rút gọn: {moi['ko']}")
                c = {**c, **moi}
                lan_rut += 1
                continue
        if qua_dai:
            van_de.append(f"dài {dd:.1f}s, chỗ trống chỉ {cho_giay:.1f}s")
        return {"so": c["so"], "ko": c["ko"], "giong": c["giong"], "file": str(f), "do_dai": round(dd, 2),
                "cho_trong": round(cho_giay, 2), "toc_do": toc_do or 1, "cer": round(sai, 3), "van_de": "; ".join(van_de)}
