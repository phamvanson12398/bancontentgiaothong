"""Giai đoạn 2: AI phân tích từng clip một (xong clip này mới sang clip sau).

Tầng A (sàng lọc): 1 ảnh lưới 3x3 + thông tin ngắn -> vai, điểm, đoạn hành động.
Tầng B (đầy đủ):  chỉ clip điểm cao; khung dày trong đoạn hành động, 4 khung/ảnh.
Kết quả lưu trong SQLite và file JSON; chạy lại thì bỏ qua phần đã xong.
AI hết lượt: công tắc dừng bật, hàm ném DangTamDung, clip đang dở giữ nguyên để làm tiếp.
"""
from __future__ import annotations

import json
from pathlib import Path

from .ai.base import AI, LoiAI, LoiTamThoi
from .ai.chay_an_toan import goi_ai
from .ai.kiem_tra import kiem_tra_a, kiem_tra_b
from .db import CSDL, DA_PHAN_TICH, DA_TAI, DIEM_THAP, LOAI, LOI
from .media import khung_hinh, loi_thoai
from .pause import CongTacDung, DangTamDung

PB_A = "A1"   # đổi phiên bản khi sửa lời nhắc; kết quả cũ vẫn giữ
PB_B = "B2"  # B2: thêm "khung" (hộp quanh vật) cho hiệu ứng và che mờ
THU_MUC_NHAC = Path(__file__).parent / "ai" / "prompts"


def _cat(s: str, n: int) -> str:
    s = (s or "").strip()
    return s if len(s) <= n else s[:n] + " …"


def thong_tin_clip(c, thu_muc: Path, loi: dict, gioi_han_thoai: int) -> str:
    tt = {}
    f = thu_muc / "thong_tin.json"
    if f.exists():
        tt = json.loads(f.read_text(encoding="utf-8"))
    dong = [
        f"Nền tảng: {c['nen_tang']} | Người đăng: {c['nguoi_dang']} | Độ dài: {c['do_dai']:.0f} giây",
        f"Tiêu đề: {c['tieu_de']}",
    ]
    if c["mo_ta"]:
        dong.append("Mô tả: " + _cat(c["mo_ta"], 1200))
    bl = tt.get("binh_luan_nguoi_dang") or []
    if bl:
        dong.append("Bình luận của chính người đăng:\n- " + "\n- ".join(_cat(x, 400) for x in bl[:5]))
    hd = tt.get("binh_luan_hang_dau") or []
    if hd:
        dong.append("Bình luận hàng đầu (người xem, không phải sự thật):\n- " + "\n- ".join(_cat(x, 200) for x in hd[:3]))
    thoai = loi_thoai.rut_gon(loi, gioi_han_thoai)
    dong.append("Lời thoại / tiếng gốc (Whisper): " + (thoai if thoai else "(không có lời nói)"))
    return "\n".join(dong)


def _goi_co_kiem_tra(ai, csdl, ct, loi_nhac, anh, kiem_tra, do_dai, clip_id, buoc, so_lan) -> dict:
    """Gọi AI, kiểm tra JSON. Sai mẫu thì chỉ gửi lại phần JSON để sửa (không gửi lại hình)."""
    loi_cuoi = ""
    nhac, hinh = loi_nhac, anh
    for _ in range(so_lan + 1):
        try:
            kq = goi_ai(ai, csdl, ct, nhac, hinh, clip_id=clip_id, buoc=buoc, so_lan_thu_lai=so_lan)
        except (LoiAI, LoiTamThoi) as e:
            loi_cuoi = str(e)
            nhac, hinh = loi_nhac, anh
            continue
        try:
            d = kq.json()
            loi = kiem_tra(d, do_dai)
        except ValueError as e:
            d, loi = None, [f"không đọc được JSON: {e}"]
        if not loi:
            return d
        loi_cuoi = "; ".join(loi)
        nhac = ("JSON dưới đây sai mẫu. Lỗi: " + loi_cuoi + "\nSửa lại cho đúng mẫu ban đầu, giữ nguyên nội dung, "
                "CHỈ trả về JSON.\n\n" + kq.van_ban[:6000])
        hinh = None
    raise LoiAI(f"{buoc}: thử {so_lan + 1} lần vẫn lỗi: {loi_cuoi[:300]}")


def phan_tich_mot_clip(c, csdl: CSDL, cfg: dict, ai: AI, ct: CongTacDung, bao=print) -> str:
    pt = cfg["phan_tich"]
    so_lan = cfg["ai"]["so_lan_thu_lai"]
    video = Path(c["file_video"])
    thu_muc = video.parent
    do_dai = float(c["do_dai"] or 0)
    luu = Path(cfg["chung"]["thu_muc_du_lieu"]) / "phan_tich"
    luu.mkdir(parents=True, exist_ok=True)

    loi = loi_thoai.nghe(video, thu_muc, pt)

    # --- Tầng A ---
    a = csdl.lay_phan_tich(c["id"], "A", PB_A)
    if a is None:
        anh = khung_hinh.anh_tang_a(video, do_dai, thu_muc)
        nhac = (THU_MUC_NHAC / "tang_a.md").read_text(encoding="utf-8") + "\n" + thong_tin_clip(c, thu_muc, loi, 800)
        a = _goi_co_kiem_tra(ai, csdl, ct, nhac, [anh], kiem_tra_a, do_dai, c["id"], "tang_a", so_lan)
        csdl.luu_phan_tich(c["id"], "A", PB_A, ai.ten, ai.model, a)
        (luu / f"{c['id']}_A.json").write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8")

    if not a["hop_le"] or a["vai"] == 0:
        csdl.sua_clip(c["id"], trang_thai=LOAI, ly_do_nhan="AI: không hợp vai nào", diem_ai=a["diem"])
        return "loại (không hợp vai)"
    if a["mau_me"]:
        csdl.sua_clip(c["id"], trang_thai=LOAI, nhan="do", ly_do_nhan="AI: có cảnh máu me")
        return "loại (máu me)"
    if a["chau_au_my"] is False:
        csdl.sua_clip(c["id"], trang_thai=LOAI, ly_do_nhan="AI: không phải châu Âu/Mỹ")
        return "loại (không phải châu Âu/Mỹ)"
    if a["diem"] < pt["diem_toi_thieu_tang_b"]:
        csdl.sua_clip(c["id"], trang_thai=DIEM_THAP, vai=a["vai"], diem_ai=a["diem"])
        return f"điểm thấp ({a['diem']}/10), giữ lại"

    # --- Tầng B ---
    b = csdl.lay_phan_tich(c["id"], "B", PB_B)
    if b is None:
        anh = khung_hinh.anh_tang_b(video, do_dai, a["hanh_dong"], pt, thu_muc)
        nhac = (THU_MUC_NHAC / "tang_b.md").read_text(encoding="utf-8") + "\n" + thong_tin_clip(c, thu_muc, loi, 3000) \
            + f"\nSàng lọc trước đó: vai {a['vai']}, đoạn hành động {a['hanh_dong']}, tóm tắt: {a['tom_tat']}"
        b = _goi_co_kiem_tra(ai, csdl, ct, nhac, anh, kiem_tra_b, do_dai, c["id"], "tang_b", so_lan)
        csdl.luu_phan_tich(c["id"], "B", PB_B, ai.ten, ai.model, b)
        (luu / f"{c['id']}_B.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")

    sua = {"trang_thai": DA_PHAN_TICH, "vai": b["vai"], "diem_ai": b["diem"]}
    if b.get("logo") and c["nhan"] == "vang":
        sua.update(nhan="cam", ly_do_nhan="Có logo/hình mờ: " + ", ".join(b["logo"])[:200])
    csdl.sua_clip(c["id"], **sua)
    return f"xong: vai {b['vai']}, điểm {b['diem']}/10" + (f", {len(b.get('khong_chac') or [])} điểm cần kiểm tra" if b.get("khong_chac") else "")


def phan_tich_hang_doi(csdl: CSDL, cfg: dict, ai: AI, ct: CongTacDung, gioi_han: int | None = None, bao=print) -> dict:
    """Chạy tuần tự, clip mới đăng trước. AI hết lượt thì DangTamDung bay ra ngoài (dừng tất cả)."""
    ds = csdl.hang_doi(DA_TAI, gioi_han)
    dem = {"xong": 0, "diem_thap": 0, "loai": 0, "loi": 0}
    for i, c in enumerate(ds, 1):
        ct.kiem_tra()
        bao(f"Đang phân tích clip {i}/{len(ds)}: [{c['id']}] {c['tieu_de'][:60]}")
        try:
            kq = phan_tich_mot_clip(c, csdl, cfg, ai, ct, bao)
        except DangTamDung:
            raise
        except LoiAI as e:
            csdl.sua_clip(c["id"], trang_thai=LOI, ghi_chu=str(e)[:300])
            csdl.ghi("PHAN_TICH", f"clip {c['id']}: {e}")
            dem["loi"] += 1
            bao(f"   lỗi, bỏ qua: {str(e)[:150]}")
            continue
        except Exception as e:  # lỗi cắt khung, file hỏng...
            csdl.sua_clip(c["id"], trang_thai=LOI, ghi_chu=f"{type(e).__name__}: {str(e)[:250]}")
            dem["loi"] += 1
            bao(f"   lỗi, bỏ qua: {type(e).__name__}: {str(e)[:150]}")
            continue
        bao(f"   {kq}")
        if kq.startswith("xong"):
            dem["xong"] += 1
        elif kq.startswith("điểm thấp"):
            dem["diem_thap"] += 1
        else:
            dem["loai"] += 1
    return dem
