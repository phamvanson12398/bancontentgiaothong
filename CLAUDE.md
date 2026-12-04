# Ghi chú cho Claude

- Tài liệu: `docs/thiet-ke.md` (tính năng, đã chốt), `docs/ke-hoach-code.md` (thứ tự code, tiết kiệm token), `docs/cai-dat-windows.md` (hướng dẫn người dùng).
- Người dùng chạy trên **Windows** (PowerShell), card NVIDIA. Code phải chạy được trên Windows: pathlib, không lệnh shell kiểu Unix, gọi CLI qua `shutil.which` (file `.cmd`), lời nhắc dài gửi qua stdin.
- Gói `xuongvideo/`, chạy bằng `python -m xuongvideo <lệnh>`. Tên hàm, biến, chữ hiện ra bằng tiếng Việt.
- Test: `python -m pytest -q`. Dùng AI giả (`ai/fake.py`) và nguồn giả, không gọi AI thật hay mạng trong test.
- Mọi trạng thái nằm trong SQLite (`db.py`). Bước nào cũng gọi `CongTacDung.kiem_tra()` trước khi làm; AI hết lượt thì `goi_ai` bật công tắc dừng.
- Mỗi giai đoạn: code + test + cập nhật `docs/cai-dat-windows.md`, rồi commit.
