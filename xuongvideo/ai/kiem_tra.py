"""Kiểm tra JSON AI trả về có đúng mẫu không. Trả danh sách lỗi (rỗng = hợp lệ)."""
from __future__ import annotations


def _so(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def kiem_tra_a(d, do_dai: float) -> list[str]:
    loi = []
    if not isinstance(d, dict):
        return ["không phải object JSON"]
    for k in ("hop_le", "mau_me"):
        if not isinstance(d.get(k), bool):
            loi.append(f"'{k}' phải là true/false")
    if d.get("chau_au_my") not in (True, False, None):
        loi.append("'chau_au_my' phải là true/false/null")
    if d.get("vai") not in (0, 1, 2, 3):
        loi.append("'vai' phải là 0, 1, 2 hoặc 3")
    if not _so(d.get("diem")) or not 0 <= d["diem"] <= 10:
        loi.append("'diem' phải là số 0-10")
    hd = d.get("hanh_dong")
    if not (isinstance(hd, list) and len(hd) == 2 and all(_so(x) for x in hd)):
        loi.append("'hanh_dong' phải là [giây_bắt_đầu, giây_kết_thúc]")
    for k in ("tom_tat", "ly_do"):
        if not isinstance(d.get(k), str):
            loi.append(f"'{k}' phải là chuỗi")
    return loi


def khung_hop_le(k) -> bool:
    return (isinstance(k, list) and len(k) == 4 and all(_so(v) and 0 <= v <= 1 for v in k)
            and k[2] > 0 and k[3] > 0 and k[0] + k[2] <= 1.01 and k[1] + k[3] <= 1.01)


def _thoi_gian_hop_le(t, do_dai: float) -> bool:
    return _so(t) and -0.5 <= t <= do_dai + 0.5


def kiem_tra_b(d, do_dai: float) -> list[str]:
    loi = []
    if not isinstance(d, dict):
        return ["không phải object JSON"]
    if d.get("vai") not in (1, 2, 3):
        loi.append("'vai' phải là 1, 2 hoặc 3")
    if not _so(d.get("diem")) or not 0 <= d["diem"] <= 10:
        loi.append("'diem' phải là số 0-10")
    ds = d.get("dien_bien")
    if not isinstance(ds, list) or not ds:
        loi.append("'dien_bien' phải là danh sách không rỗng")
    else:
        for i, x in enumerate(ds):
            if not isinstance(x, dict) or not _thoi_gian_hop_le(x.get("t"), do_dai) or not isinstance(x.get("mo_ta"), str):
                loi.append(f"dien_bien[{i}] cần 't' trong 0-{do_dai:.0f}s và 'mo_ta'")
    kk = d.get("khoanh_khac_chinh")
    if not isinstance(kk, dict) or not _thoi_gian_hop_le(kk.get("t"), do_dai):
        loi.append(f"'khoanh_khac_chinh' cần 't' trong 0-{do_dai:.0f}s")
    for i, b in enumerate(d.get("cac_ben") or []):
        if not isinstance(b, dict) or b.get("can_cu") not in ("hinh", "nguoi_dang", "tieng_goc", "doan"):
            loi.append(f"cac_ben[{i}].can_cu phải là hinh/nguoi_dang/tieng_goc/doan")
    if not isinstance(d.get("cac_ben"), list):
        loi.append("'cac_ben' phải là danh sách")
    kc = d.get("khung_cat")
    if not isinstance(kc, list) or not kc:
        loi.append("'khung_cat' phải là danh sách không rỗng")
    else:
        for i, x in enumerate(kc):
            if not isinstance(x, dict) or not _thoi_gian_hop_le(x.get("t"), do_dai) or not _so(x.get("x")) or not 0 <= x["x"] <= 1:
                loi.append(f"khung_cat[{i}] cần 't' hợp lệ và 'x' trong 0-1")
    for ten, hop in (("goi_y_hieu_ung", {"khoanh", "dung_hinh", "tua_cham", "bong_thoai", "chu_tieng_dong"}),
                     ("che_mo", {"mat", "bien_so", "chu_nuoc_ngoai"})):
        v = d.get(ten)
        if not isinstance(v, list):
            loi.append(f"'{ten}' phải là danh sách")
            continue
        for i, x in enumerate(v):
            if not isinstance(x, dict) or x.get("loai") not in hop or not _thoi_gian_hop_le(x.get("t"), do_dai):
                loi.append(f"{ten}[{i}] cần 'loai' trong {sorted(hop)} và 't' hợp lệ")
            elif x.get("khung") is not None and not khung_hop_le(x["khung"]):
                loi.append(f"{ten}[{i}].khung phải là [x, y, rộng, cao] trong 0-1")
    for k in ("logo", "khong_chac"):
        if not isinstance(d.get(k, []), list):
            loi.append(f"'{k}' phải là danh sách")
    return loi
