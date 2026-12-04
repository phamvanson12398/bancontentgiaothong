"""Máy chủ nhỏ trên máy bạn cho nút "Gửi sang tool" (bookmarklet).

Bấm nút trên trình duyệt -> mở cửa sổ nhỏ http://127.0.0.1:<cổng>/gui?url=... -> tool lưu link -> cửa sổ tự đóng.
Chỉ nghe trên 127.0.0.1 nên máy khác không gửi vào được.
"""
from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .db import CSDL
from .pause import CongTacDung
from .sources.link_tay import them_link


def bookmarklet(cong: int) -> str:
    return ("javascript:(()=>{window.open('http://127.0.0.1:%d/gui?url='+encodeURIComponent(location.href),"
            "'xv','width=460,height=180')})()" % cong)


def _trang(tieu_de: str, than: str, tu_dong: bool = False) -> bytes:
    js = "<script>setTimeout(()=>window.close(),1800)</script>" if tu_dong else ""
    return (f"<!doctype html><html lang='vi'><meta charset='utf-8'><title>{html.escape(tieu_de)}</title>"
            "<body style='font:15px system-ui;margin:24px;color:#111318'>" + than + js + "</body></html>").encode("utf-8")


def tao_may_chu(cfg: dict, duong_db, cong: int | None = None) -> ThreadingHTTPServer:
    cong = cong or cfg["may_chu"]["cong"]

    class XuLy(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _gui(self, ma: int, noi_dung: bytes, kieu="text/html; charset=utf-8"):
            self.send_response(ma)
            self.send_header("Content-Type", kieu)
            self.send_header("Content-Length", str(len(noi_dung)))
            self.end_headers()
            self.wfile.write(noi_dung)

        def do_GET(self):
            u = urlparse(self.path)
            csdl = CSDL(duong_db)
            try:
                if u.path == "/gui":
                    url = parse_qs(u.query).get("url", [""])[0]
                    if not url.startswith("http"):
                        return self._gui(400, _trang("Lỗi", "Link không hợp lệ"))
                    if CongTacDung(csdl).dang_dung():
                        csdl.ghi("GUI_TAY", f"Nhận link lúc đang dừng: {url}")
                    tb, _ = them_link(csdl, cfg, url)
                    print(f"[Gửi sang tool] {tb} | {url}", flush=True)
                    return self._gui(200, _trang("Gửi sang tool", f"<b>{html.escape(tb)}</b><br><small>{html.escape(url)}</small>", True))
                if u.path == "/api/trang-thai":
                    d = {"clip": csdl.dem_theo_trang_thai(), "tam_dung": CongTacDung(csdl).trang_thai()}
                    return self._gui(200, json.dumps(d, ensure_ascii=False).encode(), "application/json")
                if u.path == "/":
                    bm = html.escape(bookmarklet(cong), quote=True)
                    than = ("<h2>Xưởng video</h2><p>Kéo nút dưới đây lên thanh dấu trang của trình duyệt. "
                            "Khi xem một clip trên Reddit, TikTok, Instagram, Facebook hoặc X, bấm nút đó để gửi sang tool.</p>"
                            f"<p><a href='{bm}' style='display:inline-block;padding:10px 16px;background:#1F5EFF;color:#fff;"
                            "border-radius:8px;text-decoration:none;font-weight:600'>Gửi sang tool</a></p>")
                    return self._gui(200, _trang("Xưởng video", than))
                return self._gui(404, _trang("Không có", "Không có trang này"))
            finally:
                csdl.conn.close()

    return ThreadingHTTPServer(("127.0.0.1", cong), XuLy)
