"""Máy chủ web trên máy bạn: giao diện (http://127.0.0.1:<cổng>/) + nút "Gửi sang tool" (bookmarklet).

Chỉ nghe trên 127.0.0.1 nên máy khác không vào được.
"""
from __future__ import annotations

import html
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .db import CSDL
from .pause import CongTacDung
from .sources.link_tay import them_link
from .sources.youtube import KHOA_KEY, lay_key

TRANG_WEB = Path(__file__).parent / "web" / "index.html"



def _che_key(key: str) -> str:
    return (key[:4] + "…" + key[-4:]) if len(key) > 10 else ("đã nhập" if key else "")


def bookmarklet(cong: int) -> str:
    return ("javascript:(()=>{window.open('http://127.0.0.1:%d/gui?url='+encodeURIComponent(location.href),"
            "'xv','width=460,height=180')})()" % cong)


def _trang(tieu_de: str, than: str, tu_dong: bool = False) -> bytes:
    js = "<script>setTimeout(()=>window.close(),1800)</script>" if tu_dong else ""
    return (f"<!doctype html><html lang='vi'><meta charset='utf-8'><title>{html.escape(tieu_de)}</title>"
            "<body style='font:15px system-ui;margin:24px;color:#111318'>" + than + js + "</body></html>").encode("utf-8")


def _dong(r) -> dict:
    return dict(r) if r is not None else None


def tao_may_chu(cfg: dict, duong_db, cong: int | None = None, bo_chay=None) -> ThreadingHTTPServer:
    from .viec import BoChayViec

    cong = cfg["may_chu"]["cong"] if cong is None else cong
    du_lieu = Path(cfg["chung"]["thu_muc_du_lieu"]).resolve()
    bo_chay = bo_chay or BoChayViec(cfg, duong_db)

    class XuLy(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _gui(self, ma: int, noi_dung: bytes, kieu="text/html; charset=utf-8", them=None):
            self.send_response(ma)
            self.send_header("Content-Type", kieu)
            self.send_header("Content-Length", str(len(noi_dung)))
            for k, v in (them or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(noi_dung)

        def _json(self, d, ma=200):
            self._gui(ma, json.dumps(d, ensure_ascii=False, default=str).encode("utf-8"), "application/json; charset=utf-8")

        def _than(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}") if n else {}

        # ---------------- GET ----------------
        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            csdl = CSDL(duong_db)
            try:
                return self._get(u.path, q, csdl)
            except Exception as e:
                return self._json({"loi": f"{type(e).__name__}: {e}"}, 500)
            finally:
                csdl.conn.close()

        def _get(self, duong, q, csdl):
            if duong == "/":
                return self._gui(200, TRANG_WEB.read_bytes())
            if duong == "/gui":
                url = q.get("url", "")
                if not url.startswith("http"):
                    return self._gui(400, _trang("Lỗi", "Link không hợp lệ"))
                tb, _ = them_link(csdl, cfg, url)
                print(f"[Gửi sang tool] {tb} | {url}", flush=True)
                return self._gui(200, _trang("Gửi sang tool", f"<b>{html.escape(tb)}</b><br><small>{html.escape(url)}</small>", True))
            if duong == "/file":
                return self._file(q.get("p", ""))
            if duong == "/api/trang-thai":
                from .ai.chon import ten_ai
                r = csdl.conn.execute("SELECT COUNT(*), SUM(token_vao), SUM(token_ra) FROM luot_ai WHERE luc >= date('now')").fetchone()
                return self._json({
                    "clip": csdl.dem_theo_trang_thai(), "tam_dung": CongTacDung(csdl).trang_thai(), "viec": bo_chay.trang_thai(),
                    "ai": ten_ai(cfg, csdl), "ai_hom_nay": {"lan": r[0], "vao": r[1] or 0, "ra": r[2] or 0},
                    "moc_quet": [dict(x) for x in csdl.conn.execute("SELECT * FROM moc_quet ORDER BY nguon")],
                    "bookmarklet": bookmarklet(self.server.server_address[1]),
                    "youtube_key": _che_key(lay_key(cfg, csdl)), "youtube_key_tu_web": bool(csdl.doc(KHOA_KEY)),
                })
            if duong == "/api/clip":
                sql, ts = "SELECT id, nen_tang, tieu_de, nguoi_dang, ngay_dang, do_dai, luot_xem, nhan, ly_do_nhan, trang_thai, cach_vao, vai, diem_ai, trung_voi, file_video, url FROM clip", []
                if q.get("trang_thai"):
                    sql += " WHERE trang_thai=?"
                    ts.append(q["trang_thai"])
                sql += " ORDER BY ngay_dang DESC, id DESC LIMIT ?"
                ts.append(int(q.get("gioi_han", 100)))
                return self._json([dict(r) for r in csdl.conn.execute(sql, ts)])
            if duong.startswith("/api/clip/"):
                cid = int(duong.rsplit("/", 1)[1])
                return self._json({"clip": _dong(csdl.lay_clip(cid)), "A": csdl.lay_phan_tich(cid, "A"), "B": csdl.lay_phan_tich(cid, "B")})
            if duong == "/api/bo-ba":
                ds = []
                for b in csdl.conn.execute("SELECT * FROM bo_ba ORDER BY id DESC LIMIT 20"):
                    clips = []
                    for v in (1, 2, 3):
                        c = csdl.lay_clip(b[f"clip{v}"])
                        a = csdl.lay_phan_tich(c["id"], "A") or {}
                        clips.append({"vi_tri": v, "id": c["id"], "tieu_de": c["tieu_de"], "do_dai": c["do_dai"], "diem": c["diem_ai"],
                                      "nhan": c["nhan"], "tom_tat": a.get("tom_tat", ""), "file_video": c["file_video"]})
                    kb = [dict(x) for x in csdl.conn.execute("SELECT id, trang_thai FROM kich_ban WHERE bo_ba_id=? ORDER BY id DESC", (b["id"],))]
                    ds.append({**dict(b), "clips": clips, "kich_ban": kb})
                return self._json(ds)
            if duong.startswith("/api/kich-ban/"):
                from . import kich_ban
                kb_id = int(duong.rsplit("/", 1)[1])
                r = csdl.conn.execute("SELECT * FROM kich_ban WHERE id=?", (kb_id,)).fetchone()
                f = du_lieu / "giong_doc" / f"kb_{kb_id}" / "ket_qua.json"
                giong = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
                return self._json({"id": kb_id, "trang_thai": r["trang_thai"], "noi_dung": kich_ban.lay(csdl, kb_id), "giong": giong})
            if duong == "/api/kich-ban":
                return self._json([dict(x) for x in csdl.conn.execute(
                    "SELECT k.id, k.bo_ba_id, k.trang_thai, k.tao_luc, (SELECT file FROM video v WHERE v.kich_ban_id=k.id ORDER BY v.id DESC LIMIT 1) AS video FROM kich_ban k ORDER BY k.id DESC LIMIT 30")])
            if duong == "/api/giong":
                from .giong import doc
                ds = []
                for ten, mo_ta in cfg["giong"]["mo_ta"].items():
                    mau = sorted(str(p) for p in (du_lieu / "giong" / "mau").glob(f"{ten}_*.wav"))
                    ds.append({"ten": ten, "mo_ta": mo_ta, "co_ho_so": doc.ho_so(cfg, ten).exists(), "mau": mau})
                return self._json(ds)
            if duong == "/api/video":
                return self._json([dict(x) for x in csdl.conn.execute("SELECT * FROM video ORDER BY id DESC")])
            return self._gui(404, _trang("Không có", "Không có trang này"))

        def _file(self, p: str):
            f = Path(p).resolve()
            if du_lieu not in f.parents or not f.is_file():  # chỉ cho mở file trong thư mục dữ liệu
                return self._gui(403, b"Khong duoc phep")
            kieu = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            co = f.stat().st_size
            pham_vi = self.headers.get("Range")
            if pham_vi and pham_vi.startswith("bytes="):  # cho phép tua video trong trình duyệt
                a, _, b = pham_vi[6:].partition("-")
                a = int(a or 0)
                b = min(int(b) if b else co - 1, co - 1)
                with open(f, "rb") as fh:
                    fh.seek(a)
                    du = fh.read(b - a + 1)
                self.send_response(206)
                self.send_header("Content-Type", kieu)
                self.send_header("Content-Range", f"bytes {a}-{b}/{co}")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(len(du)))
                self.end_headers()
                self.wfile.write(du)
                return
            self._gui(200, f.read_bytes(), kieu, {"Accept-Ranges": "bytes"})

        # ---------------- POST ----------------
        def do_POST(self):
            csdl = CSDL(duong_db)
            try:
                return self._post(urlparse(self.path).path, self._than(), csdl)
            except Exception as e:
                return self._json({"loi": f"{type(e).__name__}: {e}"}, 500)
            finally:
                csdl.conn.close()

        def _post(self, duong, d, csdl):
            from . import bo_ba, kich_ban
            from .ai.chon import KHOA_AI, tao_ai
            if duong == "/api/viec":
                ten = d.pop("ten", "")
                if ten in ("quet", "tai", "phan_tich", "viet_kich_ban", "doc", "dung", "tao_mau") and CongTacDung(csdl).dang_dung():
                    return self._json({"loi": "Tool đang dừng vì AI hết lượt. Bấm Tiếp tục trước."}, 409)
                loi = bo_chay.chay(ten, **d)
                return self._json({"loi": loi} if loi else {"ok": True}, 409 if loi else 200)
            if duong == "/api/them-link":
                tb, cid = them_link(csdl, cfg, d.get("url", ""))
                return self._json({"thong_bao": tb, "id": cid})
            if duong == "/api/tiep-tuc":
                ct = CongTacDung(csdl)
                ok = ct.tiep_tuc(tao_ai(cfg, csdl=csdl).thu)
                return self._json({"ok": ok, "thong_bao": "Chạy tiếp được rồi" if ok else "AI vẫn chưa dùng được, tool vẫn dừng"})
            if duong == "/api/youtube-key":
                key = str(d.get("key", "")).strip()
                if key and (len(key) < 20 or " " in key):
                    return self._json({"loi": "Key không đúng dạng (key YouTube dài khoảng 39 ký tự, bắt đầu bằng AIza)"}, 400)
                csdl.dat(KHOA_KEY, key)
                return self._json({"ok": True, "thong_bao": "Đã lưu key YouTube" if key else "Đã xoá key trên giao diện, dùng key trong config.toml"})
            if duong == "/api/doi-ai":
                if d.get("ten") not in ("antigravity_cli", "claude_cli", "gia"):
                    return self._json({"loi": "AI không hợp lệ"}, 400)
                csdl.dat(KHOA_AI, d["ten"])
                return self._json({"ok": True})
            if duong.startswith("/api/clip/") and duong.endswith("/trang-thai"):
                cid = int(duong.split("/")[3])
                if d.get("trang_thai") not in ("da_tai", "trung", "loai", "da_phan_tich"):
                    return self._json({"loi": "Trạng thái không hợp lệ"}, 400)
                csdl.sua_clip(cid, trang_thai=d["trang_thai"])
                return self._json({"ok": True})
            if duong == "/api/bo-ba/de-xuat":
                ids, thieu = bo_ba.de_xuat(csdl, cfg)
                return self._json({"ids": ids, "thieu": thieu})
            if duong == "/api/bo-ba/chon":
                bo_ba.chon(csdl, int(d["id"]))
                return self._json({"ok": True})
            if duong == "/api/bo-ba/doi":
                return self._json({"thong_bao": bo_ba.doi(csdl, int(d["id"]), int(d["vi_tri"]), int(d["clip_id"]))})
            if duong == "/api/kich-ban/sua-tay":
                loi = kich_ban.sua_tay(csdl, cfg, int(d["id"]), d["so"], d["ko"], d.get("vi"))
                return self._json({"loi": loi})
            if duong == "/api/kich-ban/duyet":
                kich_ban.duyet(csdl, int(d["id"]))
                return self._json({"ok": True})
            return self._json({"loi": "Không có"}, 404)

    return ThreadingHTTPServer(("127.0.0.1", cong), XuLy)
