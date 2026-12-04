import json

import pytest

from xuongvideo.ai.base import tach_json
from xuongvideo.ai.chay_an_toan import goi_ai
from xuongvideo.ai.claude_cli import doc_ket_qua_claude
from xuongvideo.ai.fake import AIGia
from xuongvideo.ai.base import HetLuot
from xuongvideo.ai.quota import la_het_luot
from xuongvideo.db import CSDL
from xuongvideo.pause import CongTacDung, DangTamDung

MAU_AGY = ["quota", "rate limit", "429", "RESOURCE_EXHAUSTED"]
MAU_CLAUDE = ["usage limit", "rate_limit_error", "429", "credit balance is too low"]


def test_nhan_biet_het_luot():
    assert la_het_luot("Error: RESOURCE_EXHAUSTED: quota exceeded", MAU_AGY)
    assert la_het_luot("Claude AI usage limit reached|1733500000", MAU_CLAUDE)
    assert not la_het_luot("overloaded_error 529", MAU_CLAUDE)  # máy chủ bận không phải hết lượt
    assert not la_het_luot("file not found", MAU_AGY)


def test_tach_json():
    assert tach_json('Đây:\n```json\n{"a": 1}\n```') == {"a": 1}
    assert tach_json('ok {"b": [1,2]} xong') == {"b": [1, 2]}


def test_doc_ket_qua_claude():
    ra = json.dumps({"type": "result", "is_error": False, "result": '{"ok": true}',
                     "usage": {"input_tokens": 10, "cache_read_input_tokens": 90, "output_tokens": 5}})
    kq = doc_ket_qua_claude(ra, MAU_CLAUDE)
    assert kq.json() == {"ok": True} and kq.token_vao == 100 and kq.token_ra == 5
    loi = json.dumps({"is_error": True, "result": "Claude AI usage limit reached"})
    with pytest.raises(HetLuot):
        doc_ket_qua_claude(loi, MAU_CLAUDE)


def test_het_luot_dung_tat_ca_va_tiep_tuc(tmp_path):
    csdl = CSDL(tmp_path / "a.db")
    bao = []
    ct = CongTacDung(csdl, lambda t, n: bao.append(t))
    ai = AIGia(het_luot_sau=1)
    goi_ai(ai, csdl, ct, "x", clip_id=1)  # lần 1 được
    with pytest.raises(DangTamDung):
        goi_ai(ai, csdl, ct, "x", clip_id=2)  # lần 2 hết lượt
    assert ct.dang_dung() and bao == ["Tool đã dừng"]
    assert ct.trang_thai()["clip_id"] == 2
    # Mở lại tool (kết nối mới) vẫn còn đang dừng
    ct2 = CongTacDung(CSDL(tmp_path / "a.db"))
    with pytest.raises(DangTamDung):
        ct2.kiem_tra()
    # Bấm Tiếp tục nhưng AI vẫn hết lượt -> vẫn dừng
    assert not ct2.tiep_tuc(ai.thu)
    assert ct2.dang_dung()
    # Có lượt lại -> chạy tiếp
    assert ct2.tiep_tuc(AIGia().thu)
    assert not ct2.dang_dung()
    assert csdl.conn.execute("SELECT COUNT(*) FROM luot_ai").fetchone()[0] == 1
