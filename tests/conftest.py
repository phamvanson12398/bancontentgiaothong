import pytest

from xuongvideo.config import tai_cau_hinh
from xuongvideo.db import CSDL


@pytest.fixture
def cfg(tmp_path):
    c = tai_cau_hinh(tmp_path / "khong_co.toml")
    c["chung"]["thu_muc_du_lieu"] = tmp_path
    c["nguon"]["youtube"]["api_key"] = "KEY"
    return c


@pytest.fixture
def csdl(tmp_path):
    return CSDL(tmp_path / "x.db")
