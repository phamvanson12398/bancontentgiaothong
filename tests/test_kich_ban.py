import copy
import json

import pytest

from xuongvideo import bo_ba, kich_ban
from xuongvideo.ai.base import AI, KetQuaAI
from xuongvideo.db import DA_PHAN_TICH
from xuongvideo.pause import CongTacDung
from xuongvideo.sources.chung import ClipTimThay, KetQuaQuet, luu_clip


def _clip(csdl, cfg, ma, vai, diem, do_dai, nhan="vang"):
    cid = luu_clip(csdl, cfg, ClipTimThay("youtube", ma, f"u/{ma}", tieu_de=f"clip {ma}", ngay_dang="2026-11-01T00:00:00Z", do_dai=do_dai), KetQuaQuet())
    csdl.sua_clip(cid, trang_thai=DA_PHAN_TICH, vai=vai, diem_ai=diem, nhan=nhan)
    csdl.luu_phan_tich(cid, "A", "A1", "gia", "", {"tom_tat": f"tóm tắt {ma}", "hanh_dong": [1, 5]})
    csdl.luu_phan_tich(cid, "B", "B1", "gia", "", {"vai": vai, "diem": diem, "dien_bien": [{"t": 2, "mo_ta": "x"}]})
    return cid


def test_de_xuat_bo_ba(cfg, csdl):
    a1 = _clip(csdl, cfg, "a1", 1, 9, 65)
    _clip(csdl, cfg, "a2", 1, 7, 60)
    b1 = _clip(csdl, cfg, "b1", 2, 8, 35)
    _clip(csdl, cfg, "b2", 2, 6, 30)
    c1 = _clip(csdl, cfg, "c1", 3, 8, 40, nhan="cam")
    _clip(csdl, cfg, "c2", 3, 8, 40)
    ids, thieu = bo_ba.de_xuat(csdl, cfg)
    assert len(ids) == 2 and not thieu  # chỉ đủ clip cho 2 bộ không trùng nhau
    b = csdl.conn.execute("SELECT * FROM bo_ba WHERE id=?", (ids[0],)).fetchone()
    assert (b["clip1"], b["clip2"]) == (a1, b1) and b["clip3"] != c1  # nhãn cam bị trừ điểm nhẹ
    bo_ba.chon(csdl, ids[0])
    # Đề xuất lại: không dùng lại clip của bộ đã chọn
    ids2, _ = bo_ba.de_xuat(csdl, cfg)
    b2 = csdl.conn.execute("SELECT * FROM bo_ba WHERE id=?", (ids2[0],)).fetchone()
    assert a1 not in (b2["clip1"], b2["clip2"], b2["clip3"])


def _kich_ban_mau(ids):
    def clip(vi_tri, cid, cau):
        return {"vi_tri": vi_tri, "clip_id": cid, "doan_cat": [0, 30], "cau": cau,
                "hieu_ung": [{"loai": "dung_hinh", "t": 10, "den": 10, "vat": "xe trắng", "giu_giay": 3},
                             {"loai": "khoanh", "t": 12, "den": 14, "vat": "xe trắng", "giu_giay": None}]}
    dan = lambda t, ko: {"loai": "dan", "t": t, "giong": "dan_nam", "ko": ko, "vi": "...", "can_kiem_tra": ""}
    return {
        "tieu_de": {"dong1": "깜빡이 없이 끼어든 차", "dong2": "누구 잘못일까?", "tu_nhan": ["끼어든"]},
        "clip": [
            clip(1, ids[0], [dan(0, "이 상황, 누구 잘못일까요?"),
                             {"loai": "bong_thoai", "t": 8, "giong": None, "ben": "블박차", "suy_doan": False, "ko": "깜빡이도 안 켰잖아!", "vi": "", "can_kiem_tra": ""},
                             dan(20, "한국이었다면 차로 변경 신호가 중요합니다."),
                             dan(28, "여러분 생각은 어떠세요? 댓글로 알려주세요.")]),
            clip(2, ids[1], [dan(0, "이번엔 웃긴 장면입니다."), {"loai": "tieng_dong", "t": 5, "giong": None, "ko": "쾅", "vi": ""}]),
            clip(3, ids[2], [dan(0, "그리고 바로 경찰이 등장합니다.")]),
        ],
        "caption": "누구 잘못일까요?", "hashtag": ["#블랙박스"],
    }


class AIKichBan(AI):
    ten = "gia"

    def __init__(self, tra_ve):
        self.tra_ve = tra_ve  # danh sách câu trả lời lần lượt
        self.nhac = []

    def goi(self, loi_nhac, anh=None):
        self.nhac.append((loi_nhac, anh))
        return KetQuaAI(json.dumps(self.tra_ve.pop(0), ensure_ascii=False))


@pytest.fixture
def bo(cfg, csdl):
    ids = [_clip(csdl, cfg, "a", 1, 9, 60), _clip(csdl, cfg, "b", 2, 8, 35), _clip(csdl, cfg, "c", 3, 8, 40)]
    cur = csdl.conn.execute("INSERT INTO bo_ba (clip1, clip2, clip3, diem, trang_thai, tao_luc) VALUES (?,?,?,0,'da_chon','x')", ids)
    csdl.conn.commit()
    return cur.lastrowid, ids


def test_luat_kich_ban(cfg, bo):
    _, ids = bo
    dd = {i: 60.0 for i in ids}
    d = _kich_ban_mau(ids)
    assert kich_ban.kiem_tra_kich_ban(d, cfg, ids, dd)[0] == []
    xau = copy.deepcopy(d)
    xau["clip"][0]["cau"][2]["ko"] = "이건 상대차 과실입니다."            # kết luận ai sai
    xau["clip"][1]["cau"][0]["ko"] = "500미터 앞에서 BMW가"               # chữ số, chữ Latin
    xau["clip"][0]["cau"][1]["ko"] = "너 진짜 왜 그렇게 운전하는 거야 정말 이해가 하나도 안 돼"  # bóng thoại quá dài
    xau["clip"][0]["cau"][3]["ko"] = "다음 영상에서 만나요."               # clip 1 không kết bằng câu hỏi
    loi = " | ".join(kich_ban.kiem_tra_kich_ban(xau, cfg, ids, dd)[0])
    for tu in ("과실", "chữ số", "chữ Latin", "bóng thoại", "câu hỏi"):
        assert tu in loi


def test_viet_sai_luat_thi_ai_sua_chi_gui_chu(cfg, csdl, bo):
    bo_id, ids = bo
    tot = _kich_ban_mau(ids)
    xau = copy.deepcopy(tot)
    xau["clip"][0]["cau"][2]["ko"] = "상대차 과실 백 퍼센트"
    ai = AIKichBan([xau, tot])
    kb_id = kich_ban.viet(csdl, cfg, ai, CongTacDung(csdl), bo_id, bao=lambda *a: None)
    assert len(ai.nhac) == 2 and all(anh is None for _, anh in ai.nhac)   # không gửi hình
    assert "과실" in ai.nhac[1][0] and "vi phạm luật" in ai.nhac[1][0]
    d = kich_ban.lay(csdl, kb_id)
    assert d["clip"][0]["cau"][0]["so"] == "1.1"
    assert (cfg["chung"]["thu_muc_du_lieu"] / "kich_ban" / f"kich_ban_{kb_id}.md").exists()


def test_sua_mot_cau(cfg, csdl, bo):
    bo_id, ids = bo
    kb_id = kich_ban.viet(csdl, cfg, AIKichBan([_kich_ban_mau(ids)]), CongTacDung(csdl), bo_id, bao=lambda *a: None)
    moi = {"loai": "dan", "t": 20, "giong": "dan_nam", "ko": "한국이었다면 신호 위반으로 보일 수 있습니다.", "vi": "Ở Hàn có thể bị coi là vi phạm."}
    ai = AIKichBan([moi])
    kich_ban.sua_cau(csdl, cfg, ai, CongTacDung(csdl), kb_id, "1.3", "nói rõ hơn")
    assert len(ai.nhac[0][0]) < 3000  # chỉ gửi câu đó và vài câu quanh nó
    assert kich_ban.lay(csdl, kb_id)["clip"][0]["cau"][2]["ko"].startswith("한국이었다면 신호")
    assert kich_ban.sua_tay(csdl, cfg, kb_id, "1.3", "3초 전에") != []      # sửa tay sai luật thì không lưu
    assert kich_ban.sua_tay(csdl, cfg, kb_id, "1.3", "삼 초 전에 신호를 켰습니다.") == []
