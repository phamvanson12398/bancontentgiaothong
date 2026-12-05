"""SQLite: mọi trạng thái của tool nằm ở đây, nên dừng ở đâu chạy tiếp ở đó."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# Trạng thái clip
MOI = "moi"                  # mới vào, chưa tải
DA_TAI = "da_tai"            # đã tải, chờ phân tích
GAN_GIONG = "gan_giong"      # giống một clip cũ nhưng không chắc: chờ người dùng xem
TRUNG = "trung"              # trùng clip đã có: bỏ qua
LOAI = "loai"                # nhãn đỏ hoặc người dùng loại
DIEM_THAP = "diem_thap"      # AI sàng lọc chấm thấp: giữ lại, chưa phân tích đầy đủ
DA_PHAN_TICH = "da_phan_tich"
DA_DUNG = "da_dung"          # đã nằm trong video đã xuất
LOI = "loi"

SCHEMA = """
CREATE TABLE IF NOT EXISTS clip (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nen_tang TEXT NOT NULL,
  ma_goc TEXT NOT NULL,
  url TEXT NOT NULL,
  tieu_de TEXT DEFAULT '',
  mo_ta TEXT DEFAULT '',
  nguoi_dang TEXT DEFAULT '',
  ngay_dang TEXT,
  do_dai REAL,
  luot_xem INTEGER,
  nhan TEXT DEFAULT 'vang',
  ly_do_nhan TEXT DEFAULT '',
  trang_thai TEXT NOT NULL DEFAULT 'moi',
  cach_vao TEXT NOT NULL DEFAULT 'tu_quet',
  tu_khoa TEXT DEFAULT '',
  diem_so_bo REAL DEFAULT 0,
  file_video TEXT,
  van_tay TEXT,
  trung_voi INTEGER,
  them TEXT DEFAULT '{}',
  tao_luc TEXT NOT NULL,
  UNIQUE (nen_tang, ma_goc)
);
CREATE INDEX IF NOT EXISTS clip_trang_thai ON clip (trang_thai, ngay_dang);
CREATE TABLE IF NOT EXISTS moc_quet (
  nguon TEXT PRIMARY KEY,
  moi_nhat TEXT,
  cu_nhat TEXT,
  het_lich_su INTEGER DEFAULT 0,
  quet_luc TEXT,
  ghi_chu TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS trang_thai_chung (
  khoa TEXT PRIMARY KEY,
  gia_tri TEXT
);
CREATE TABLE IF NOT EXISTS nhat_ky (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  luc TEXT NOT NULL,
  muc TEXT NOT NULL,
  noi_dung TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS phan_tich (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  clip_id INTEGER NOT NULL,
  tang TEXT NOT NULL,
  phien_ban TEXT NOT NULL,
  nha_cung_cap TEXT,
  model TEXT,
  ket_qua TEXT NOT NULL,
  luc TEXT NOT NULL,
  UNIQUE (clip_id, tang, phien_ban)
);
CREATE TABLE IF NOT EXISTS bo_ba (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  clip1 INTEGER NOT NULL,
  clip2 INTEGER NOT NULL,
  clip3 INTEGER NOT NULL,
  diem REAL,
  trang_thai TEXT NOT NULL DEFAULT 'de_xuat',
  tao_luc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS kich_ban (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  bo_ba_id INTEGER NOT NULL,
  noi_dung TEXT NOT NULL,
  trang_thai TEXT NOT NULL DEFAULT 'nhap',
  nha_cung_cap TEXT,
  model TEXT,
  tao_luc TEXT NOT NULL,
  sua_luc TEXT
);
CREATE TABLE IF NOT EXISTS video (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kich_ban_id INTEGER NOT NULL,
  file TEXT NOT NULL,
  do_dai REAL,
  tao_luc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS luot_ai (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  luc TEXT NOT NULL,
  nha_cung_cap TEXT,
  model TEXT,
  clip_id INTEGER,
  buoc TEXT,
  token_vao INTEGER,
  token_ra INTEGER
);
"""


def bay_gio() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class CSDL:
    def __init__(self, duong_dan: str | Path):
        Path(duong_dan).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(duong_dan), timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        self._nang_cap()

    def _nang_cap(self) -> None:
        """Thêm cột mới cho cơ sở dữ liệu tạo từ bản cũ."""
        co = {r[1] for r in self.conn.execute("PRAGMA table_info(clip)")}
        for ten, kieu in (("vai", "INTEGER"), ("diem_ai", "REAL"), ("ghi_chu", "TEXT DEFAULT ''")):
            if ten not in co:
                self.conn.execute(f"ALTER TABLE clip ADD COLUMN {ten} {kieu}")
        self.conn.commit()

    # --- kết quả phân tích ---
    def lay_phan_tich(self, clip_id: int, tang: str, phien_ban: str | None = None):
        sql = "SELECT * FROM phan_tich WHERE clip_id=? AND tang=?"
        ts = [clip_id, tang]
        if phien_ban:
            sql += " AND phien_ban=?"
            ts.append(phien_ban)
        r = self.conn.execute(sql + " ORDER BY id DESC LIMIT 1", ts).fetchone()
        return json.loads(r["ket_qua"]) if r else None

    def luu_phan_tich(self, clip_id: int, tang: str, phien_ban: str, ai_ten: str, model: str, ket_qua: dict) -> None:
        self.conn.execute(
            "INSERT INTO phan_tich (clip_id, tang, phien_ban, nha_cung_cap, model, ket_qua, luc) VALUES (?,?,?,?,?,?,?) "
            "ON CONFLICT(clip_id, tang, phien_ban) DO UPDATE SET ket_qua=excluded.ket_qua, nha_cung_cap=excluded.nha_cung_cap, model=excluded.model, luc=excluded.luc",
            (clip_id, tang, phien_ban, ai_ten, model, json.dumps(ket_qua, ensure_ascii=False), bay_gio()),
        )
        self.conn.commit()

    # --- nhật ký ---
    def ghi(self, muc: str, noi_dung: str) -> None:
        self.conn.execute("INSERT INTO nhat_ky (luc, muc, noi_dung) VALUES (?,?,?)", (bay_gio(), muc, noi_dung))
        self.conn.commit()

    # --- trạng thái chung (key/value) ---
    def doc(self, khoa: str, mac_dinh=None):
        r = self.conn.execute("SELECT gia_tri FROM trang_thai_chung WHERE khoa=?", (khoa,)).fetchone()
        return json.loads(r[0]) if r else mac_dinh

    def dat(self, khoa: str, gia_tri) -> None:
        self.conn.execute(
            "INSERT INTO trang_thai_chung (khoa, gia_tri) VALUES (?,?) "
            "ON CONFLICT(khoa) DO UPDATE SET gia_tri=excluded.gia_tri",
            (khoa, json.dumps(gia_tri, ensure_ascii=False)),
        )
        self.conn.commit()

    # --- clip ---
    def tim_clip(self, nen_tang: str, ma_goc: str):
        return self.conn.execute("SELECT * FROM clip WHERE nen_tang=? AND ma_goc=?", (nen_tang, ma_goc)).fetchone()

    def lay_clip(self, clip_id: int):
        return self.conn.execute("SELECT * FROM clip WHERE id=?", (clip_id,)).fetchone()

    def them_clip(self, **f) -> int:
        f.setdefault("tao_luc", bay_gio())
        if isinstance(f.get("them"), dict):
            f["them"] = json.dumps(f["them"], ensure_ascii=False)
        cot = ",".join(f)
        cur = self.conn.execute(f"INSERT INTO clip ({cot}) VALUES ({','.join('?' * len(f))})", tuple(f.values()))
        self.conn.commit()
        return cur.lastrowid

    def sua_clip(self, clip_id: int, **f) -> None:
        if isinstance(f.get("them"), dict):
            f["them"] = json.dumps(f["them"], ensure_ascii=False)
        dat = ",".join(f"{k}=?" for k in f)
        self.conn.execute(f"UPDATE clip SET {dat} WHERE id=?", (*f.values(), clip_id))
        self.conn.commit()

    def hang_doi(self, trang_thai: str, gioi_han: int | None = None):
        """Clip theo trạng thái, mới đăng trước (ưu tiên clip mới)."""
        sql = "SELECT * FROM clip WHERE trang_thai=? ORDER BY ngay_dang DESC, id DESC"
        if gioi_han:
            sql += f" LIMIT {int(gioi_han)}"
        return self.conn.execute(sql, (trang_thai,)).fetchall()

    def dem_theo_trang_thai(self) -> dict:
        return {r[0]: r[1] for r in self.conn.execute("SELECT trang_thai, COUNT(*) FROM clip GROUP BY trang_thai")}

    # --- mốc quét ---
    def lay_moc(self, nguon: str) -> dict:
        r = self.conn.execute("SELECT * FROM moc_quet WHERE nguon=?", (nguon,)).fetchone()
        return dict(r) if r else {"nguon": nguon, "moi_nhat": None, "cu_nhat": None, "het_lich_su": 0, "quet_luc": None, "ghi_chu": ""}

    def luu_moc(self, moc: dict) -> None:
        moc = {**moc, "quet_luc": bay_gio()}
        self.conn.execute(
            "INSERT INTO moc_quet (nguon, moi_nhat, cu_nhat, het_lich_su, quet_luc, ghi_chu) VALUES (:nguon,:moi_nhat,:cu_nhat,:het_lich_su,:quet_luc,:ghi_chu) "
            "ON CONFLICT(nguon) DO UPDATE SET moi_nhat=excluded.moi_nhat, cu_nhat=excluded.cu_nhat, het_lich_su=excluded.het_lich_su, quet_luc=excluded.quet_luc, ghi_chu=excluded.ghi_chu",
            moc,
        )
        self.conn.commit()
