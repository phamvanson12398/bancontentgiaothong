"""Ghép bộ 3 (clip 1 tranh cãi, clip 2 hài, clip 3 quả báo). Không gọi AI, không tốn token."""
from __future__ import annotations

from itertools import product

from .db import CSDL, DA_PHAN_TICH, bay_gio

TOP_MOI_VAI = 6


def _ung_vien(csdl: CSDL, vai: int, bo_qua: set[int]):
    ds = csdl.conn.execute(
        "SELECT * FROM clip WHERE trang_thai=? AND vai=? ORDER BY diem_ai DESC, ngay_dang DESC", (DA_PHAN_TICH, vai)
    ).fetchall()
    return [c for c in ds if c["id"] not in bo_qua][:TOP_MOI_VAI]


def _clip_da_giu(csdl: CSDL) -> set[int]:
    """Clip đã nằm trong bộ đã chọn hoặc đã xuất: không đề xuất lại."""
    s = set()
    for r in csdl.conn.execute("SELECT clip1, clip2, clip3 FROM bo_ba WHERE trang_thai IN ('da_chon','da_xuat')"):
        s.update(r)
    return s


def diem_bo(ba, muc_tieu: tuple[float, float]) -> float:
    tong = sum((c["do_dai"] or 0) for c in ba)
    lech = max(0.0, muc_tieu[0] - tong, tong - muc_tieu[1])
    phat_cam = sum(0.3 for c in ba if c["nhan"] == "cam")
    return round(sum(c["diem_ai"] or 0 for c in ba) - lech / 20 - phat_cam, 2)


def de_xuat(csdl: CSDL, cfg: dict) -> tuple[list[int], list[str]]:
    """Tạo tối đa N bộ không trùng clip. Trả (id các bộ, vai còn thiếu)."""
    kb = cfg["kich_ban"]
    muc = tuple(kb["do_dai_muc_tieu"])
    csdl.conn.execute("DELETE FROM bo_ba WHERE trang_thai='de_xuat'")
    bo_qua = _clip_da_giu(csdl)
    ids, thieu = [], []
    for _ in range(kb["so_bo_de_xuat"]):
        uv = [_ung_vien(csdl, v, bo_qua) for v in (1, 2, 3)]
        thieu = [f"vai {v}" for v, ds in zip((1, 2, 3), uv) if not ds]
        if thieu:
            if ids:  # đã có ít nhất 1 bộ: chỉ là không đủ clip cho thêm bộ
                thieu = []
            break
        tot = max(product(*uv), key=lambda ba: diem_bo(ba, muc))
        cur = csdl.conn.execute("INSERT INTO bo_ba (clip1, clip2, clip3, diem, trang_thai, tao_luc) VALUES (?,?,?,?,?,?)",
                                (tot[0]["id"], tot[1]["id"], tot[2]["id"], diem_bo(tot, muc), "de_xuat", bay_gio()))
        ids.append(cur.lastrowid)
        bo_qua.update(c["id"] for c in tot)
    csdl.conn.commit()
    return ids, thieu


def chon(csdl: CSDL, bo_id: int) -> None:
    csdl.conn.execute("UPDATE bo_ba SET trang_thai='da_chon' WHERE id=?", (bo_id,))
    csdl.conn.execute("DELETE FROM bo_ba WHERE trang_thai='de_xuat'")
    csdl.conn.commit()


def doi(csdl: CSDL, bo_id: int, vi_tri: int, clip_id: int) -> str:
    c = csdl.lay_clip(clip_id)
    if not c or c["trang_thai"] != DA_PHAN_TICH:
        return "Clip này chưa phân tích xong"
    if c["vai"] != vi_tri:
        canh_bao = f" (lưu ý: AI xếp clip này vai {c['vai']})"
    else:
        canh_bao = ""
    csdl.conn.execute(f"UPDATE bo_ba SET clip{int(vi_tri)}=? WHERE id=?", (clip_id, bo_id))
    csdl.conn.commit()
    return "Đã đổi" + canh_bao


def mo_ta(csdl: CSDL, bo_id: int) -> str:
    b = csdl.conn.execute("SELECT * FROM bo_ba WHERE id=?", (bo_id,)).fetchone()
    ten_vai = {1: "Tranh cãi", 2: "Hài", 3: "Quả báo"}
    dong = [f"Bộ {b['id']} · điểm {b['diem']} · {b['trang_thai']}"]
    tong = 0
    for v in (1, 2, 3):
        c = csdl.lay_clip(b[f"clip{v}"])
        a = csdl.lay_phan_tich(c["id"], "A") or {}
        tong += c["do_dai"] or 0
        dong.append(f"  Vai {v} · {ten_vai[v]}: [{c['id']}] {c['tieu_de'][:55]} · {c['do_dai']:.0f}s · điểm {c['diem_ai']} · nhãn {c['nhan']}")
        if a.get("tom_tat"):
            dong.append(f"      {a['tom_tat']}")
    dong.append(f"  Tổng {tong:.0f} giây")
    return "\n".join(dong)
