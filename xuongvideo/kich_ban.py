"""Giai đoạn 3: viết kịch bản tiếng Hàn cho bộ 3 đã chọn.

Một lần gọi AI cho cả video, CHỈ gửi chữ (bản phân tích tầng B), không gửi hình.
Code kiểm tra luật (không kết luận ai sai, không chữ số trong câu đọc, bóng thoại ngắn...).
Sai luật thì gửi lại lỗi để AI sửa. Sửa một câu thì chỉ gửi câu đó và vài câu quanh nó.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .ai.base import AI, LoiAI, tach_json
from .ai.chay_an_toan import goi_ai
from .db import CSDL, bay_gio
from .pause import CongTacDung

THU_MUC_NHAC = Path(__file__).parent / "ai" / "prompts"
GIONG = {"dan_nam", "nam_tre", "nam_trung_nien", "nam_gia", "nu_tre", "nu_trung_nien", "nu_gia", "tre_em", "canh_sat", "thi_tham"}
LOAI_CAU = {"dan", "bong_thoai", "chu_hanh_dong", "tieng_dong", "thoai_goc"}
LOAI_HU = {"khoanh", "dung_hinh", "tua_cham"}


def dem_chu(s: str) -> int:
    return len(re.sub(r"\s", "", s or ""))


def am_tiet(s: str) -> int:
    return len(re.findall(r"[\uac00-\ud7a3]", s or ""))


def _so(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def kiem_tra_cau(c: dict, cfg: dict, doan: list | None = None, vi_tri: int | None = None) -> list[str]:
    kb = cfg["kich_ban"]
    nhan = f"clip {vi_tri} câu '{(c.get('ko') or '')[:15]}'" if vi_tri else "câu"
    loi = []
    if c.get("loai") not in LOAI_CAU:
        return [f"{nhan}: 'loai' phải là một trong {sorted(LOAI_CAU)}"]
    if not isinstance(c.get("ko"), str) or not c["ko"].strip():
        loi.append(f"{nhan}: thiếu 'ko'")
    if not _so(c.get("t")):
        loi.append(f"{nhan}: thiếu 't'")
    elif doan and not (doan[0] - 0.5 <= c["t"] <= doan[1] + 0.5):
        loi.append(f"{nhan}: t={c['t']} nằm ngoài doan_cat {doan}")
    ko = c.get("ko") or ""
    if c["loai"] == "dan" or (c.get("giong") and c["loai"] != "thoai_goc"):  # câu được đọc bằng giọng
        if c.get("giong") not in GIONG:
            loi.append(f"{nhan}: 'giong' phải là một trong {sorted(GIONG)}")
        sach = ko.replace("[laughter]", "")
        if re.search(r"[0-9]", sach):
            loi.append(f"{nhan}: câu đọc có chữ số, phải viết bằng Hangul")
        if re.search(r"[A-Za-z]", sach):
            loi.append(f"{nhan}: câu đọc có chữ Latin, tên riêng phải viết bằng Hangul")
    if c["loai"] == "dan":
        for cum in kb["cum_cam"]:
            if cum in ko:
                loi.append(f"{nhan}: lời dẫn có '{cum}' (không được kết luận ai sai / tỷ lệ lỗi)")
    if c["loai"] == "bong_thoai":
        if dem_chu(ko) > kb["chu_toi_da_bong_thoai"]:
            loi.append(f"{nhan}: bóng thoại {dem_chu(ko)} chữ, tối đa {kb['chu_toi_da_bong_thoai']}")
        if not c.get("ben"):
            loi.append(f"{nhan}: bóng thoại thiếu 'ben'")
        if not isinstance(c.get("suy_doan"), bool):
            loi.append(f"{nhan}: bóng thoại cần 'suy_doan' true/false")
    return loi


def kiem_tra_kich_ban(d, cfg: dict, clip_ids: list[int], do_dai: dict[int, float]) -> tuple[list[str], list[str]]:
    """Trả (lỗi phải sửa, cảnh báo cho người duyệt)."""
    kb = cfg["kich_ban"]
    loi, canh_bao = [], []
    if not isinstance(d, dict):
        return ["không phải object JSON"], []
    td = d.get("tieu_de") or {}
    for k in ("dong1", "dong2"):
        if not isinstance(td.get(k), str) or not td[k].strip():
            loi.append(f"tieu_de.{k} bị thiếu")
        elif dem_chu(td[k]) > kb["chu_toi_da_tieu_de"]:
            loi.append(f"tieu_de.{k} dài {dem_chu(td[k])} chữ, tối đa {kb['chu_toi_da_tieu_de']}")
    ds = d.get("clip")
    if not isinstance(ds, list) or len(ds) != 3:
        return loi + ["'clip' phải có đúng 3 phần tử"], canh_bao
    for i, cl in enumerate(ds, 1):
        if cl.get("vi_tri") != i or cl.get("clip_id") != clip_ids[i - 1]:
            loi.append(f"clip thứ {i} phải có vi_tri={i}, clip_id={clip_ids[i - 1]}")
            continue
        dd = do_dai[cl["clip_id"]]
        doan = cl.get("doan_cat")
        if not (isinstance(doan, list) and len(doan) == 2 and all(_so(x) for x in doan) and 0 <= doan[0] < doan[1] <= dd + 0.5):
            loi.append(f"clip {i}: doan_cat phải là [bắt_đầu, kết_thúc] trong 0-{dd:.0f}s")
            doan = None
        cau = cl.get("cau")
        if not isinstance(cau, list) or not cau:
            loi.append(f"clip {i}: thiếu 'cau'")
            continue
        for c in cau:
            loi += kiem_tra_cau(c, cfg, doan, i) if isinstance(c, dict) else [f"clip {i}: câu không phải object"]
        tg = [c.get("t") for c in cau if isinstance(c, dict) and _so(c.get("t"))]
        if tg != sorted(tg):
            loi.append(f"clip {i}: các câu phải xếp theo thời gian")
        dan = [c for c in cau if isinstance(c, dict) and c.get("loai") == "dan"]
        if i == 1 and dan and "?" not in dan[-1].get("ko", "") and "?" not in (dan[-2].get("ko", "") if len(dan) > 1 else ""):
            loi.append("clip 1: phải kết bằng câu hỏi cho người xem")
        hu = cl.get("hieu_ung")
        if not isinstance(hu, list):
            loi.append(f"clip {i}: 'hieu_ung' phải là danh sách")
            hu = []
        for h in hu:
            if not isinstance(h, dict) or h.get("loai") not in LOAI_HU or not _so(h.get("t")):
                loi.append(f"clip {i}: hiệu ứng cần 'loai' trong {sorted(LOAI_HU)} và 't'")
            elif h["loai"] == "dung_hinh" and not (_so(h.get("giu_giay")) and 1.5 <= h["giu_giay"] <= 6):
                loi.append(f"clip {i}: dừng hình cần 'giu_giay' trong 1,5-6 giây")
        # Ước lượng thời gian đọc: chỉ cảnh báo, giai đoạn giọng sẽ chỉnh thật
        if doan:
            giu = sum(h.get("giu_giay") or 0 for h in hu if isinstance(h, dict) and h.get("loai") == "dung_hinh")
            doc = sum(am_tiet(c.get("ko", "")) for c in dan) / kb["am_tiet_moi_giay"]
            co = (doan[1] - doan[0]) + giu
            if doc > co * 1.15:
                canh_bao.append(f"clip {i}: lời dẫn cần khoảng {doc:.0f}s nhưng đoạn hình chỉ {co:.0f}s, có thể phải rút gọn")
    for c in _moi_cau(d):
        if c.get("can_kiem_tra"):
            canh_bao.append(f"câu {c.get('so', '?')}: {c['can_kiem_tra']}")
    return loi, canh_bao


def _moi_cau(d):
    for cl in d.get("clip") or []:
        for c in cl.get("cau") or []:
            if isinstance(c, dict):
                yield c


def danh_so(d: dict) -> dict:
    from .ai.kiem_tra import khung_hop_le

    for cl in d["clip"]:
        for h in cl.get("hieu_ung") or []:
            if h.get("khung") is not None and not khung_hop_le(h["khung"]):
                h["khung"] = None  # hộp sai thì bỏ, tool sẽ không khoanh được vật đó

        for i, c in enumerate(cl["cau"], 1):
            c["so"] = f"{cl['vi_tri']}.{i}"
    return d


def _du_lieu_clip(csdl: CSDL, vi_tri: int, clip_id: int) -> dict:
    c = csdl.lay_clip(clip_id)
    a = csdl.lay_phan_tich(clip_id, "A") or {}
    b = csdl.lay_phan_tich(clip_id, "B") or {}
    return {"vi_tri": vi_tri, "clip_id": clip_id, "tieu_de_goc": c["tieu_de"], "do_dai": c["do_dai"],
            "nen_tang": c["nen_tang"], "nguoi_dang": c["nguoi_dang"], "tom_tat": a.get("tom_tat"),
            "doan_hanh_dong": a.get("hanh_dong"), "phan_tich": b}


def viet(csdl: CSDL, cfg: dict, ai: AI, ct: CongTacDung, bo_id: int, bao=print) -> int:
    b = csdl.conn.execute("SELECT * FROM bo_ba WHERE id=?", (bo_id,)).fetchone()
    ids = [b["clip1"], b["clip2"], b["clip3"]]
    do_dai = {i: float(csdl.lay_clip(i)["do_dai"]) for i in ids}
    du_lieu = [_du_lieu_clip(csdl, v, cid) for v, cid in zip((1, 2, 3), ids)]
    goc = (THU_MUC_NHAC / "tang_c.md").read_text(encoding="utf-8") + "\n" + \
        json.dumps(du_lieu, ensure_ascii=False, separators=(",", ":"))
    nhac = goc
    so_lan = cfg["ai"]["so_lan_thu_lai"]
    loi = []
    for lan in range(so_lan + 1):
        kq = goi_ai(ai, csdl, ct, nhac, None, clip_id=ids[0], buoc="kich_ban", so_lan_thu_lai=so_lan)
        try:
            d = kq.json()
            loi, canh_bao = kiem_tra_kich_ban(d, cfg, ids, do_dai)
        except ValueError as e:
            d, loi, canh_bao = None, [f"không đọc được JSON: {e}"], []
        if not loi:
            break
        bao(f"   Kịch bản chưa đúng luật ({len(loi)} lỗi), nhờ AI sửa...")
        nhac = ("Kịch bản JSON dưới đây vi phạm luật. Lỗi:\n- " + "\n- ".join(loi[:30]) +
                "\nSửa đúng các lỗi đó, giữ phần còn lại, CHỈ trả về JSON đầy đủ.\n\n" + kq.van_ban[:20000])
    else:
        raise LoiAI("Kịch bản vẫn sai luật sau khi sửa: " + "; ".join(loi[:5]))
    d = danh_so(d)
    loi, canh_bao = kiem_tra_kich_ban(d, cfg, ids, do_dai)
    d["canh_bao"] = canh_bao
    cur = csdl.conn.execute("INSERT INTO kich_ban (bo_ba_id, noi_dung, trang_thai, nha_cung_cap, model, tao_luc) VALUES (?,?,?,?,?,?)",
                            (bo_id, json.dumps(d, ensure_ascii=False), "nhap", ai.ten, ai.model, bay_gio()))
    csdl.conn.commit()
    kb_id = cur.lastrowid
    xuat_ban_doc(csdl, cfg, kb_id)
    return kb_id


def lay(csdl: CSDL, kb_id: int) -> dict:
    r = csdl.conn.execute("SELECT * FROM kich_ban WHERE id=?", (kb_id,)).fetchone()
    if not r:
        raise LoiAI(f"Không có kịch bản {kb_id}")
    return json.loads(r["noi_dung"])


def _luu(csdl: CSDL, kb_id: int, d: dict) -> None:
    csdl.conn.execute("UPDATE kich_ban SET noi_dung=?, sua_luc=?, trang_thai='nhap' WHERE id=?",
                      (json.dumps(d, ensure_ascii=False), bay_gio(), kb_id))
    csdl.conn.commit()


def sua_cau(csdl: CSDL, cfg: dict, ai: AI, ct: CongTacDung, kb_id: int, so: str, yeu_cau: str) -> dict:
    """Chỉ gửi câu cần sửa + 2 câu trước/sau, không gửi cả kịch bản."""
    d = lay(csdl, kb_id)
    for cl in d["clip"]:
        for i, c in enumerate(cl["cau"]):
            if c.get("so") != so:
                continue
            quanh = cl["cau"][max(0, i - 2): i + 3]
            nhac = ((THU_MUC_NHAC / "sua_cau.md").read_text(encoding="utf-8") +
                    f"\nYêu cầu của người duyệt: {yeu_cau}\nĐoạn hình của clip: {cl['doan_cat']}\n"
                    f"Các câu xung quanh: {json.dumps(quanh, ensure_ascii=False)}\nCâu cần sửa: {json.dumps(c, ensure_ascii=False)}")
            loi = []
            for _ in range(cfg["ai"]["so_lan_thu_lai"] + 1):
                kq = goi_ai(ai, csdl, ct, nhac, None, buoc="sua_cau")
                try:
                    moi = tach_json(kq.van_ban)
                except ValueError as e:
                    loi = [str(e)]
                    continue
                moi = {**c, **moi, "so": so}
                loi = kiem_tra_cau(moi, cfg, cl["doan_cat"], cl["vi_tri"])
                if not loi:
                    cl["cau"][i] = moi
                    _luu(csdl, kb_id, d)
                    xuat_ban_doc(csdl, cfg, kb_id)
                    return moi
                nhac += "\nBản vừa rồi sai luật: " + "; ".join(loi) + ". Sửa lại."
            raise LoiAI("Không sửa được câu: " + "; ".join(loi))
    raise LoiAI(f"Không có câu {so}")


def sua_tay(csdl: CSDL, cfg: dict, kb_id: int, so: str, ko: str, vi: str | None = None) -> list[str]:
    """Người duyệt tự gõ lại câu tiếng Hàn. Trả lỗi luật nếu có (không lưu khi sai)."""
    d = lay(csdl, kb_id)
    for cl in d["clip"]:
        for i, c in enumerate(cl["cau"]):
            if c.get("so") == so:
                moi = {**c, "ko": ko, "can_kiem_tra": ""}
                if vi is not None:
                    moi["vi"] = vi
                loi = kiem_tra_cau(moi, cfg, cl["doan_cat"], cl["vi_tri"])
                if not loi:
                    cl["cau"][i] = moi
                    _luu(csdl, kb_id, d)
                    xuat_ban_doc(csdl, cfg, kb_id)
                return loi
    return [f"Không có câu {so}"]


def duyet(csdl: CSDL, kb_id: int) -> None:
    csdl.conn.execute("UPDATE kich_ban SET trang_thai='da_duyet', sua_luc=? WHERE id=?", (bay_gio(), kb_id))
    csdl.conn.commit()


def xuat_ban_doc(csdl: CSDL, cfg: dict, kb_id: int) -> Path:
    """File Markdown dễ đọc để duyệt: câu Hàn + nghĩa Việt + chỗ cần kiểm tra."""
    d = lay(csdl, kb_id)
    ten = {1: "Tranh cãi", 2: "Hài", 3: "Quả báo"}
    loai = {"dan": "Dẫn", "bong_thoai": "Bóng thoại", "chu_hanh_dong": "Chú thích", "tieng_dong": "Tiếng động", "thoai_goc": "Thoại gốc"}
    dong = [f"# Kịch bản {kb_id}", "", f"**Tiêu đề:** {d['tieu_de']['dong1']} / {d['tieu_de']['dong2']}  (nhấn: {', '.join(d['tieu_de'].get('tu_nhan') or [])})", ""]
    if d.get("canh_bao"):
        dong += ["## Cần bạn kiểm tra", ""] + [f"- {x}" for x in d["canh_bao"]] + [""]
    for cl in d["clip"]:
        c = csdl.lay_clip(cl["clip_id"])
        dong += [f"## Clip {cl['vi_tri']} · {ten[cl['vi_tri']]} · [{c['id']}] {c['tieu_de'][:60]}", f"Đoạn dùng: {cl['doan_cat'][0]}s – {cl['doan_cat'][1]}s · {c['url']}", "",
                 "| Số | Giây | Loại | Giọng / bên | Tiếng Hàn | Tiếng Việt |", "|---|---|---|---|---|---|"]
        for x in cl["cau"]:
            ai_noi = x.get("giong") or (x.get("ben", "") + (" (속마음)" if x.get("suy_doan") else ""))
            canh = " ⚠" if x.get("can_kiem_tra") else ""
            dong.append(f"| {x['so']}{canh} | {x['t']} | {loai.get(x['loai'], x['loai'])} | {ai_noi} | {x['ko']} | {x.get('vi', '')} |")
        hu = ", ".join(f"{h['loai']} {h['t']}s ({h.get('vat', '')})" for h in cl.get("hieu_ung") or [])
        dong += ["", f"Hiệu ứng: {hu}", ""]
    dong += ["## Caption", "", d.get("caption", ""), "", " ".join(d.get("hashtag") or [])]
    out = Path(cfg["chung"]["thu_muc_du_lieu"]) / "kich_ban" / f"kich_ban_{kb_id}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(dong), encoding="utf-8")
    return out
