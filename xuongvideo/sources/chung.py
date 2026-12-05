"""Phần chung cho các nguồn tự quét: quét mới trước, rồi lùi về quá khứ, nhớ 2 mốc."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..db import CSDL, DA_TAI, GAN_GIONG, LOAI, LOI, MOI
from .nhan import diem_so_bo, gan_nhan, la_giao_thong, qua_loc_do_dai


class HetHanMucNguon(Exception):
    """Nguồn này hết hạn mức hôm nay (vd YouTube). Chỉ dừng nguồn này, phần khác chạy tiếp."""


@dataclass
class ClipTimThay:
    nen_tang: str
    ma_goc: str
    url: str
    tieu_de: str = ""
    mo_ta: str = ""
    nguoi_dang: str = ""
    ngay_dang: str | None = None   # ISO UTC
    do_dai: float | None = None
    luot_xem: int | None = None
    quoc_gia: str | None = None
    them: dict = field(default_factory=dict)


@dataclass
class KetQuaQuet:
    tim_thay: int = 0
    moi: int = 0
    bo_qua_da_co: int = 0
    loai: int = 0
    ghi_chu: str = ""


def luu_clip(csdl: CSDL, cfg: dict, c: ClipTimThay, kq: KetQuaQuet, tu_khoa: str = "", cach_vao: str = "tu_quet") -> int | None:
    """Lưu clip mới. Clip đã có (đã dùng, đã phân tích, bị loại...) thì bỏ qua, không làm lại."""
    kq.tim_thay += 1
    if csdl.tim_clip(c.nen_tang, c.ma_goc):
        kq.bo_qua_da_co += 1
        return None
    if not qua_loc_do_dai(cfg, c.do_dai):
        kq.loai += 1
        return None
    nhan, ly_do = gan_nhan(cfg, c.tieu_de, c.mo_ta, c.nguoi_dang, c.quoc_gia)
    if nhan != "do" and cach_vao == "tu_quet" and c.them.get("loai_vi"):
        nhan, ly_do = "do", c.them["loai_vi"]
    if nhan != "do" and cach_vao == "tu_quet":
        ok, ly = la_giao_thong(cfg, c.tieu_de, c.mo_ta, " ".join(c.them.get("the") or []))
        if not ok:
            nhan, ly_do = "do", ly
    trang_thai = LOAI if nhan == "do" else MOI
    if nhan == "do":
        kq.loai += 1
    else:
        kq.moi += 1
    return csdl.them_clip(
        nen_tang=c.nen_tang, ma_goc=c.ma_goc, url=c.url, tieu_de=c.tieu_de, mo_ta=c.mo_ta,
        nguoi_dang=c.nguoi_dang, ngay_dang=c.ngay_dang, do_dai=c.do_dai, luot_xem=c.luot_xem,
        nhan=nhan, ly_do_nhan=ly_do, trang_thai=trang_thai, cach_vao=cach_vao, tu_khoa=tu_khoa,
        diem_so_bo=diem_so_bo(c.luot_xem, c.ngay_dang), them=c.them,
    )


def loc_lai(csdl: CSDL, cfg: dict) -> int:
    """Áp lại bộ lọc giao thông cho clip tự quét chưa phân tích (mới, đã tải, lỗi). Trả số clip bị loại."""
    so = 0
    for c in csdl.conn.execute(
        "SELECT id, tieu_de, mo_ta, them FROM clip WHERE cach_vao='tu_quet' AND trang_thai IN (?,?,?,?)",
        (MOI, DA_TAI, LOI, GAN_GIONG),
    ).fetchall():
        try:
            the = " ".join((json.loads(c["them"] or "{}") or {}).get("the") or [])
        except (TypeError, ValueError):
            the = ""
        ok, ly = la_giao_thong(cfg, c["tieu_de"] or "", c["mo_ta"] or "", the)
        if not ok:
            csdl.sua_clip(c["id"], trang_thai=LOAI, nhan="do", ly_do_nhan=ly)
            so += 1
    if so:
        csdl.ghi("LOC", f"lọc lại: loại {so} clip không phải giao thông")
    return so


class NguonTuQuet:
    """Lớp con chỉ cần viết `trang(tu_khoa, sau, truoc, token)`:
    trả (danh sách clip mới nhất trước, token trang sau hoặc None)."""

    ten = "nguon"

    def __init__(self, cfg: dict, csdl: CSDL):
        self.cfg = cfg
        self.csdl = csdl

    def trang(self, tu_khoa: str, sau: str | None, truoc: str | None, token):
        raise NotImplementedError

    def quet(self, tu_khoa: str, so_trang_cu: int | None = None, so_trang_moi_toi_da: int = 20) -> KetQuaQuet:
        so_trang_cu = so_trang_cu or self.cfg["nguon"]["so_trang_cu_moi_lan"]
        khoa = f"{self.ten}:{tu_khoa}"
        moc = self.csdl.lay_moc(khoa)
        kq = KetQuaQuet()

        def xu_ly(ds):
            for c in ds:
                luu_clip(self.csdl, self.cfg, c, kq, tu_khoa)
                if c.ngay_dang:
                    if not moc["moi_nhat"] or c.ngay_dang > moc["moi_nhat"]:
                        moc["moi_nhat"] = c.ngay_dang
                    if not moc["cu_nhat"] or c.ngay_dang < moc["cu_nhat"]:
                        moc["cu_nhat"] = c.ngay_dang

        try:
            # 1) Phần mới đăng kể từ lần quét trước
            if moc["moi_nhat"]:
                sau, token = moc["moi_nhat"], None
                for _ in range(so_trang_moi_toi_da):
                    ds, token = self.trang(tu_khoa, sau, None, token)
                    xu_ly([c for c in ds if not c.ngay_dang or c.ngay_dang > sau])
                    if not token:
                        break
            # 2) Lùi tiếp về quá khứ từ mốc cũ nhất
            if not moc["het_lich_su"]:
                truoc, token = moc["cu_nhat"], None
                for _ in range(so_trang_cu):
                    ds, token = self.trang(tu_khoa, None, truoc, token)
                    if not ds:
                        moc["het_lich_su"] = 1
                        break
                    xu_ly(ds)
                    if not token:
                        # hết trang của lần tìm này: tìm tiếp trước mốc cũ nhất mới
                        if truoc is not None and moc["cu_nhat"] >= truoc:
                            moc["het_lich_su"] = 1  # không lùi thêm được nữa
                            break
                        truoc = moc["cu_nhat"]
            moc["ghi_chu"] = "Đã quét hết" if moc["het_lich_su"] else "Đang quét phần cũ"
        except HetHanMucNguon as e:
            moc["ghi_chu"] = f"Dừng: {e}"
            kq.ghi_chu = moc["ghi_chu"]
            self.csdl.luu_moc(moc)
            raise
        self.csdl.luu_moc(moc)
        kq.ghi_chu = moc["ghi_chu"]
        return kq
