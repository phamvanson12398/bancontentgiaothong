"""Dòng lệnh: python -m xuongvideo <lệnh>. Gõ `python -m xuongvideo -h` để xem các lệnh."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from .config import GOC, tai_cau_hinh
from .db import CSDL
from .pause import CongTacDung, DangTamDung
from .thong_bao import bao_len_may


def _mo(cfg) -> tuple[CSDL, CongTacDung]:
    csdl = CSDL(Path(cfg["chung"]["thu_muc_du_lieu"]) / "xuong.db")
    return csdl, CongTacDung(csdl, bao_len_may)


def lenh_khoi_tao(cfg, a):
    dich = GOC / "config.toml"
    if dich.exists():
        print(f"Đã có {dich}, không ghi đè.")
    else:
        shutil.copy(GOC / "config.example.toml", dich)
        print(f"Đã tạo {dich}. Mở file này, điền api_key YouTube và chọn AI.")
    _mo(cfg)
    print("Đã tạo cơ sở dữ liệu.")
    thieu = [t for t in ("ffmpeg", "agy", "claude") if not shutil.which(t)]
    if thieu:
        print("Chưa thấy các lệnh:", ", ".join(thieu), "(agy hoặc claude chỉ cần một trong hai)")


def lenh_quet(cfg, a):
    from .sources.chung import HetHanMucNguon

    from .sources.chung import loc_lai

    csdl, ct = _mo(cfg)
    ct.kiem_tra()
    so = loc_lai(csdl, cfg)
    if so:
        print(f"Lọc lại hàng đợi: loại {so} clip không phải giao thông")
    nguon = []
    if cfg["nguon"]["youtube"]["bat"] and a.nguon in (None, "youtube"):
        from .sources.youtube import YouTube
        nguon.append((YouTube(cfg, csdl), cfg["nguon"]["youtube"]["tu_khoa"]))
    if cfg["nguon"]["dailymotion"]["bat"] and a.nguon in (None, "dailymotion"):
        from .sources.dailymotion import Dailymotion
        nguon.append((Dailymotion(cfg, csdl), cfg["nguon"]["dailymotion"]["tu_khoa"]))
    tong = {"tim_thay": 0, "moi": 0, "bo_qua_da_co": 0, "loai": 0}
    for n, ds_tu in nguon:
        for tu in ds_tu:
            try:
                kq = n.quet(tu)
            except HetHanMucNguon as e:
                print(f"[{n.ten}] dừng nguồn này: {e}")
                break
            except Exception as e:
                print(f"[{n.ten}] '{tu}' lỗi: {str(e)[:150]}")
                csdl.ghi("QUET", f"{n.ten} '{tu}' lỗi: {e}")
                continue
            print(f"[{n.ten}] '{tu}': tìm thấy {kq.tim_thay}, mới {kq.moi}, đã có {kq.bo_qua_da_co}, loại {kq.loai} · {kq.ghi_chu}")
            for k in tong:
                tong[k] += getattr(kq, k)
    print(f"\nTổng: tìm thấy {tong['tim_thay']}, mới vào hàng đợi {tong['moi']}, bỏ qua vì đã có {tong['bo_qua_da_co']}, loại {tong['loai']}")


def lenh_them(cfg, a):
    from .sources.link_tay import them_link

    csdl, ct = _mo(cfg)
    for url in a.url:
        tb, _ = them_link(csdl, cfg, url)
        print(f"{tb} | {url}")


def lenh_tai(cfg, a):
    from .media.tai import tai_hang_doi

    csdl, ct = _mo(cfg)
    ct.kiem_tra()
    if a.thu_lai_loi:
        from .media.tai import dat_lai_loi
        print(f"Đưa {dat_lai_loi(csdl)} clip lỗi về hàng đợi.")
    d = tai_hang_doi(csdl, cfg, a.so)
    if d.get("dung"):
        print("DỪNG:", d["dung"])
    print(f"Đã tải {d['da_tai']}, trùng {d['trung']}, gần giống (chờ bạn xem) {d['gan_giong']}, lỗi {d['loi']}")


def lenh_phan_tich(cfg, a):
    from .ai.chon import tao_ai
    from .phan_tich import phan_tich_hang_doi

    csdl, ct = _mo(cfg)
    ct.kiem_tra()
    ai = tao_ai(cfg, a.ai, csdl)
    print(f"AI: {ai.ten} {ai.model}".strip())
    d = phan_tich_hang_doi(csdl, cfg, ai, ct, a.so)
    print(f"\nXong {d['xong']}, điểm thấp {d['diem_thap']}, loại {d['loai']}, lỗi {d['loi']}")


def lenh_xem(cfg, a):
    import json as _j

    csdl, _ = _mo(cfg)
    c = csdl.lay_clip(a.clip_id)
    if not c:
        print("Không có clip này")
        return
    print(f"[{c['id']}] {c['tieu_de']}\n{c['url']}\nTrạng thái: {c['trang_thai']} | nhãn {c['nhan']} {c['ly_do_nhan'] or ''} | vai {c['vai']} | điểm AI {c['diem_ai']}")
    for tang in ("A", "B"):
        kq = csdl.lay_phan_tich(c["id"], tang)
        if kq:
            print(f"\n--- Tầng {tang} ---")
            print(_j.dumps(kq, ensure_ascii=False, indent=1))


def lenh_bo_ba(cfg, a):
    from . import bo_ba

    csdl, _ = _mo(cfg)
    if a.viec == "de-xuat":
        ids, thieu = bo_ba.de_xuat(csdl, cfg)
        for i in ids:
            print(bo_ba.mo_ta(csdl, i) + "\n")
        if thieu:
            print(f"Thiếu clip cho: {', '.join(thieu)}. Quét, tải và phân tích thêm rồi đề xuất lại.")
        if ids:
            print("Chọn bộ: python -m xuongvideo bo-ba chon <số bộ>")
    elif a.viec == "xem":
        ds = csdl.conn.execute("SELECT id FROM bo_ba ORDER BY id DESC LIMIT 10").fetchall()
        for r in ds:
            print(bo_ba.mo_ta(csdl, r[0]) + "\n")
        if not ds:
            print("Chưa có bộ nào. Gõ: python -m xuongvideo bo-ba de-xuat")
    elif a.viec == "chon":
        bo_ba.chon(csdl, a.so[0])
        print(bo_ba.mo_ta(csdl, a.so[0]))
        print(f"\nViết kịch bản: python -m xuongvideo kich-ban viet {a.so[0]}")
    elif a.viec == "doi":
        if len(a.so) != 3:
            print("Cách dùng: bo-ba doi <số bộ> <vị trí 1|2|3> <số clip>")
            return
        print(bo_ba.doi(csdl, *a.so))
        print(bo_ba.mo_ta(csdl, a.so[0]))


def lenh_kich_ban(cfg, a):
    from . import kich_ban

    csdl, ct = _mo(cfg)
    if a.viec == "viet":
        from .ai.chon import tao_ai

        ct.kiem_tra()
        ai = tao_ai(cfg, a.ai, csdl)
        print(f"Đang viết kịch bản cho bộ {a.so} bằng {ai.ten}...")
        kb_id = kich_ban.viet(csdl, cfg, ai, ct, int(a.so))
        f = kich_ban.xuat_ban_doc(csdl, cfg, kb_id)
        d = kich_ban.lay(csdl, kb_id)
        print(f"Xong kịch bản {kb_id}. Mở file để duyệt: {f}")
        if d.get("canh_bao"):
            print(f"Có {len(d['canh_bao'])} chỗ cần bạn kiểm tra (đánh dấu ⚠ trong file).")
        print(f"Duyệt: python -m xuongvideo kich-ban duyet {kb_id}")
    elif a.viec == "xem":
        print(kich_ban.xuat_ban_doc(csdl, cfg, int(a.so)).read_text(encoding="utf-8"))
    elif a.viec == "sua":
        from .ai.chon import tao_ai

        if not (a.cau and a.noi_dung):
            print('Cách dùng: kich-ban sua <số kịch bản> --cau 1.3 --noi-dung "yêu cầu sửa"')
            return
        moi = kich_ban.sua_cau(csdl, cfg, tao_ai(cfg, a.ai, csdl), ct, int(a.so), a.cau, a.noi_dung)
        print(f"Câu {a.cau} mới: {moi['ko']}\n  ({moi.get('vi', '')})")
    elif a.viec == "sua-tay":
        if not (a.cau and a.noi_dung):
            print('Cách dùng: kich-ban sua-tay <số kịch bản> --cau 1.3 --noi-dung "câu tiếng Hàn" [--nghia "tiếng Việt"]')
            return
        loi = kich_ban.sua_tay(csdl, cfg, int(a.so), a.cau, a.noi_dung, a.nghia)
        print("Đã lưu." if not loi else "Chưa lưu, câu sai luật:\n- " + "\n- ".join(loi))
    elif a.viec == "duyet":
        kich_ban.duyet(csdl, int(a.so))
        print(f"Đã duyệt kịch bản {a.so}. Bước sau: đọc giọng (giai đoạn 4).")


def _engine_va_tai_nghe(cfg):
    from .giong.engine import OmniVoiceEngine
    from .giong.kiem_tra import NgheWhisper

    print("Đang nạp OmniVoice và Whisper (lần đầu sẽ tải model, hơi lâu)...")
    return OmniVoiceEngine(cfg["giong"]["num_step"]), NgheWhisper(cfg["phan_tich"])


def lenh_giong(cfg, a):
    from .giong import doc

    ds_ten = list(cfg["giong"]["mo_ta"])
    if a.viec == "xem":
        for ten in ds_ten:
            hs = doc.ho_so(cfg, ten)
            print(f"  {ten:15} {'có hồ sơ' if hs.exists() else 'CHƯA có hồ sơ'} · {cfg['giong']['mo_ta'][ten]}")
        return
    if a.viec == "tao-mau":
        ten_ds = ds_ten if a.ten == "tat-ca" else [a.ten]
        for t in ten_ds:
            if t not in cfg["giong"]["mo_ta"]:
                print(f"Không có giọng '{t}'. Các giọng: {', '.join(ds_ten)}")
                return
        engine, nghe = _engine_va_tai_nghe(cfg)
        for t in ten_ds:
            print(f"Giọng {t} ({cfg['giong']['mo_ta'][t]}):")
            doc.tao_mau(cfg, engine, nghe, t, a.so or 4)
        print("Nghe các file trên rồi chọn: python -m xuongvideo giong chon <tên> <số mẫu>")
    elif a.viec == "chon":
        if not a.so:
            print("Cách dùng: giong chon <tên> <số mẫu>")
            return
        engine, _ = _engine_va_tai_nghe(cfg)
        print(f"Đã lưu hồ sơ giọng: {doc.chon_mau(cfg, engine, a.ten, a.so)}")


def lenh_doc(cfg, a):
    from . import kich_ban
    from .ai.chon import tao_ai
    from .giong import doc

    csdl, ct = _mo(cfg)
    ct.kiem_tra()
    r = csdl.conn.execute("SELECT trang_thai FROM kich_ban WHERE id=?", (a.kb,)).fetchone()
    if not r:
        print("Không có kịch bản này")
        return
    if r[0] != "da_duyet":
        print(f"Kịch bản {a.kb} chưa duyệt. Gõ: python -m xuongvideo kich-ban duyet {a.kb}")
        return
    ai = tao_ai(cfg, a.ai, csdl)

    def rut_gon(so, cho_giay):
        am_tiet = max(4, int(cho_giay * cfg["kich_ban"]["am_tiet_moi_giay"] * 0.95))
        moi = kich_ban.sua_cau(csdl, cfg, ai, ct, a.kb, so,
                               f"Rút gọn câu để đọc vừa {cho_giay:.1f} giây (tối đa khoảng {am_tiet} âm tiết Hangul), giữ ý chính.")
        kich_ban.duyet(csdl, a.kb)  # rút gọn để vừa thời gian, giữ trạng thái đã duyệt
        return moi

    engine, nghe = _engine_va_tai_nghe(cfg)
    d = doc.doc_kich_ban(csdl, cfg, a.kb, engine, nghe, ct, rut_gon)
    print(f"\nĐọc xong {d['xong']} câu, cần bạn nghe lại {d['can_kiem_tra']}, bỏ qua (đã có) {d['bo_qua']}")
    print(f"File giọng: {Path(cfg['chung']['thu_muc_du_lieu']) / 'giong_doc' / f'kb_{a.kb}'}")


def lenh_dung(cfg, a):
    from .render.dung import Dung

    csdl, ct = _mo(cfg)
    ct.kiem_tra()
    r = csdl.conn.execute("SELECT trang_thai FROM kich_ban WHERE id=?", (a.kb,)).fetchone()
    if not r or r[0] != "da_duyet":
        print(f"Kịch bản {a.kb} chưa có hoặc chưa duyệt.")
        return
    d = Dung(csdl, cfg, a.kb, ct)
    print(f"Video dài {d.dtg.tong:.0f} giây.")
    out = d.xuat(a.den)
    print(f"\nXong: {out}")
    if not a.den:
        print(f"Thư mục cho CapCut và caption: {out.parent}")


def lenh_may_chu(cfg, a):
    from .may_chu import tao_may_chu

    csdl, _ = _mo(cfg)
    srv = tao_may_chu(cfg, csdl.conn.execute("PRAGMA database_list").fetchone()[2], a.cong)
    dia_chi = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"Giao diện: {dia_chi}  (để cửa sổ này mở; Ctrl+C để tắt)")
    if not getattr(a, "khong_mo", False):
        import webbrowser
        webbrowser.open(dia_chi)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def lenh_trang_thai(cfg, a):
    csdl, ct = _mo(cfg)
    tt = ct.trang_thai()
    if tt:
        print(f"!!! ĐANG DỪNG từ {tt['luc']}: {tt['ly_do']}")
        if tt.get("clip_id"):
            print(f"    Clip đang dở: {tt['clip_id']} (bước {tt.get('buoc')})")
        print("    Xử lý xong gõ: python -m xuongvideo tiep-tuc")
    print("Clip theo trạng thái:", csdl.dem_theo_trang_thai() or "chưa có")
    for r in csdl.conn.execute("SELECT * FROM moc_quet ORDER BY nguon"):
        print(f"  {r['nguon']}: lùi tới {r['cu_nhat'] or '-'}, mới nhất {r['moi_nhat'] or '-'} · {r['ghi_chu']}")
    r = csdl.conn.execute("SELECT COUNT(*), SUM(token_vao), SUM(token_ra) FROM luot_ai WHERE luc >= date('now')").fetchone()
    if r[0]:
        print(f"AI hôm nay: {r[0]} lần gọi, token vào {r[1] or 0}, ra {r[2] or 0}")


def lenh_tiep_tuc(cfg, a):
    from .ai.chon import tao_ai

    csdl, ct = _mo(cfg)
    if not ct.dang_dung():
        print("Tool không bị dừng.")
        return
    ai = tao_ai(cfg, a.ai, csdl)
    print(f"Đang gọi thử {ai.ten}...")
    if ct.tiep_tuc(ai.thu):
        print("Được rồi, tool chạy tiếp từ chỗ dừng.")
    else:
        print("Vẫn chưa dùng được, tool vẫn dừng. Xem nhật ký để biết lỗi.")


def lenh_thu_ai(cfg, a):
    from .ai.chon import tao_ai

    csdl, _ = _mo(cfg)
    ai = tao_ai(cfg, a.ai, csdl)
    print(f"Gọi thử {ai.ten}...")
    try:
        print("OK" if ai.thu() else "AI trả lời nhưng không đúng mẫu")
    except Exception as e:
        print(f"Lỗi: {type(e).__name__}: {str(e)[:300]}")


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    p = argparse.ArgumentParser(prog="python -m xuongvideo", description="Xưởng video giao thông cho TikTok Hàn")
    p.add_argument("--config", help="đường dẫn config.toml")
    sp = p.add_subparsers(dest="lenh", required=True)
    sp.add_parser("khoi-tao", help="tạo config.toml và cơ sở dữ liệu").set_defaults(f=lenh_khoi_tao)
    q = sp.add_parser("quet", help="quét YouTube và Dailymotion (mới trước, bỏ qua clip đã có)")
    q.add_argument("--nguon", choices=["youtube", "dailymotion"])
    q.set_defaults(f=lenh_quet)
    t = sp.add_parser("them", help="thêm link gửi tay")
    t.add_argument("url", nargs="+")
    t.set_defaults(f=lenh_them)
    d = sp.add_parser("tai", help="tải clip mới và kiểm tra trùng")
    d.add_argument("--so", type=int, default=20, help="tải tối đa bao nhiêu clip")
    d.add_argument("--thu-lai-loi", action="store_true", help="đưa clip tải lỗi về hàng đợi rồi tải lại")
    d.set_defaults(f=lenh_tai)
    for ten in ("giao-dien", "may-chu"):
        m = sp.add_parser(ten, help="mở giao diện web (kèm nút 'Gửi sang tool')")
        m.add_argument("--cong", type=int)
        m.add_argument("--khong-mo", dest="khong_mo", action="store_true", help="không tự mở trình duyệt")
        m.set_defaults(f=lenh_may_chu)
    pt = sp.add_parser("phan-tich", help="AI phân tích từng clip đã tải (mới trước)")
    pt.add_argument("--so", type=int, help="phân tích tối đa bao nhiêu clip")
    pt.add_argument("--ai", choices=["antigravity_cli", "claude_cli", "gia"], help="dùng AI khác cài đặt cho lần này")
    pt.set_defaults(f=lenh_phan_tich)
    x = sp.add_parser("xem", help="xem kết quả phân tích của một clip")
    x.add_argument("clip_id", type=int)
    x.set_defaults(f=lenh_xem)
    bb = sp.add_parser("bo-ba", help="ghép bộ 3 clip: de-xuat | xem | chon <bộ> | doi <bộ> <vị trí> <clip>")
    bb.add_argument("viec", choices=["de-xuat", "xem", "chon", "doi"])
    bb.add_argument("so", nargs="*", type=int)
    bb.set_defaults(f=lenh_bo_ba)
    kb = sp.add_parser("kich-ban", help="kịch bản: viet <bộ> | xem <kb> | sua <kb> | sua-tay <kb> | duyet <kb>")
    kb.add_argument("viec", choices=["viet", "xem", "sua", "sua-tay", "duyet"])
    kb.add_argument("so")
    kb.add_argument("--cau", help="số câu, ví dụ 1.3")
    kb.add_argument("--noi-dung", dest="noi_dung", help="yêu cầu sửa (sua) hoặc câu tiếng Hàn mới (sua-tay)")
    kb.add_argument("--nghia", help="nghĩa tiếng Việt mới (sua-tay)")
    kb.add_argument("--ai", choices=["antigravity_cli", "claude_cli", "gia"])
    kb.set_defaults(f=lenh_kich_ban)
    gi = sp.add_parser("giong", help="giọng: xem | tao-mau <tên|tat-ca> | chon <tên> <số mẫu>")
    gi.add_argument("viec", choices=["xem", "tao-mau", "chon"])
    gi.add_argument("ten", nargs="?", default="dan_nam")
    gi.add_argument("so", nargs="?", type=int)
    gi.set_defaults(f=lenh_giong)
    dc = sp.add_parser("doc", help="đọc giọng cho kịch bản đã duyệt")
    dc.add_argument("kb", type=int)
    dc.add_argument("--ai", choices=["antigravity_cli", "claude_cli", "gia"], help="AI dùng để rút gọn câu quá dài")
    dc.set_defaults(f=lenh_doc)
    du = sp.add_parser("dung", help="dựng video từ kịch bản đã duyệt và giọng đã đọc")
    du.add_argument("kb", type=int)
    du.add_argument("--den", type=float, help="chỉ dựng thử tới giây này (xem nhanh, không đánh dấu đã dùng)")
    du.set_defaults(f=lenh_dung)
    sp.add_parser("trang-thai", help="xem tình hình").set_defaults(f=lenh_trang_thai)
    for ten, f, h in (("tiep-tuc", lenh_tiep_tuc, "bấm Tiếp tục sau khi đã xử lý hết lượt"), ("thu-ai", lenh_thu_ai, "gọi thử AI")):
        x = sp.add_parser(ten, help=h)
        x.add_argument("--ai", choices=["antigravity_cli", "claude_cli", "gia"])
        x.set_defaults(f=f)
    a = p.parse_args(argv)
    cfg = tai_cau_hinh(a.config)
    try:
        a.f(cfg, a)
    except DangTamDung as e:
        print(f"!!! Tool đang dừng: {e}\nXử lý xong gõ: python -m xuongvideo tiep-tuc")
        sys.exit(2)
