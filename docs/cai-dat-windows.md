# Cài và chạy tool trên Windows

Đang có:
- **Giai đoạn 0–1:** quét YouTube + Dailymotion, nút "Gửi sang tool", tải clip, nhận ra clip trùng, công tắc dừng khi AI hết lượt.
- **Giai đoạn 2:** AI phân tích từng clip (sàng lọc rồi phân tích đầy đủ), Whisper nghe lời thoại.

Mọi lệnh dưới đây gõ trong **PowerShell**.

## 1. Cài phần mềm (một lần)

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
winget install Git.Git
```

Cài xong thì **đóng PowerShell, mở lại** để máy nhận lệnh mới.

## 2. Lấy code về

```powershell
cd $HOME\Documents
git clone -b claude/eloquent-fermi-t0anwc https://github.com/phamvanson12398/bancontentgiaothong.git
cd bancontentgiaothong
```

Repo là riêng tư nên Git sẽ mở cửa sổ đăng nhập GitHub.

## 3. Tạo môi trường Python

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Nếu báo lỗi "running scripts is disabled", chạy một lần lệnh sau rồi kích hoạt lại:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Mỗi lần mở PowerShell mới để dùng tool, chạy lại `.venv\Scripts\Activate.ps1`.

## 4. Khởi tạo và điền key YouTube

```powershell
python -m xuongvideo khoi-tao
notepad config.toml
```

Lấy key YouTube (miễn phí):
1. Vào console.cloud.google.com, tạo một project.
2. Tìm "YouTube Data API v3", bấm **Enable**.
3. Vào **Credentials** → **Create credentials** → **API key**.
4. Dán key vào dòng `api_key = ""` trong `config.toml`, lưu lại.

Trong `config.toml` bạn cũng sửa được từ khóa tìm kiếm, độ dài clip, danh sách chủ bản quyền, chọn AI.

## 5. Dùng

| Việc | Lệnh |
|---|---|
| Quét YouTube và Dailymotion | `python -m xuongvideo quet` |
| Chỉ quét một nguồn | `python -m xuongvideo quet --nguon dailymotion` |
| Thêm link tay | `python -m xuongvideo them "https://www.reddit.com/r/..."` |
| Tải clip mới (mới đăng trước) và kiểm tra trùng | `python -m xuongvideo tai --so 20` |
| Xem tình hình | `python -m xuongvideo trang-thai` |
| Bật nút "Gửi sang tool" | `python -m xuongvideo may-chu` |

Mỗi lần `quet`: lấy clip mới đăng kể từ lần trước, rồi lùi thêm vài trang về quá khứ. Chạy nhiều lần thì lùi dần tới hết lịch sử. Clip đã có (đã dùng, đã phân tích, bị loại) thì bỏ qua.

Clip tải về nằm ở `du_lieu\clip\<số>\video.mp4`.

### Nút "Gửi sang tool"

1. Chạy `python -m xuongvideo may-chu`, để cửa sổ đó mở.
2. Mở trình duyệt vào `http://127.0.0.1:8765/`.
3. Kéo nút xanh **Gửi sang tool** lên thanh dấu trang (bấm Ctrl+Shift+B nếu chưa thấy thanh này).
4. Khi xem một clip trên Reddit, TikTok, Instagram, Facebook hoặc X, bấm nút đó. Một cửa sổ nhỏ hiện "Đã thêm vào hàng đợi" rồi tự đóng.

## 6. AI phân tích (giai đoạn 2)

Cài một trong hai AI, đăng nhập, rồi gọi thử:

- **Claude:** `irm https://claude.ai/install.ps1 | iex`, sau đó gõ `claude` một lần để đăng nhập.
- **Antigravity:** cài Antigravity, bật lệnh `agy`, chạy `agy` một lần để đăng nhập tài khoản Google.

```powershell
python -m xuongvideo thu-ai --ai claude_cli
python -m xuongvideo thu-ai --ai antigravity_cli
```

Chọn AI mặc định trong `config.toml`, dòng `nha_cung_cap` ("antigravity_cli" hoặc "claude_cli").

### Chạy phân tích

```powershell
python -m xuongvideo phan-tich --so 5
python -m xuongvideo xem 12
```

- Lần đầu nên chạy `--so 5` để xem kết quả và số token trước khi chạy nhiều.
- Tool làm từng clip một, clip mới đăng trước, hiện "Đang phân tích clip x/y".
- Mỗi clip: AI xem 1 ảnh ghép 9 khung để chấm điểm (tầng A). Chỉ clip từ 6/10 điểm mới được xem kỹ (tầng B). Sửa ngưỡng ở `diem_toi_thieu_tang_b`.
- Clip bị loại khi: không hợp vai nào, có máu me, không phải châu Âu/Mỹ. Clip điểm thấp được giữ lại (trạng thái `diem_thap`).
- `xem <số clip>` in kết quả: diễn biến, lập luận mỗi bên, khung cắt, gợi ý hiệu ứng, điểm chưa chắc.
- `trang-thai` cho biết số token AI đã dùng hôm nay.
- Tắt giữa chừng rồi chạy lại: clip đã xong không phân tích lại.

### Whisper (nghe lời thoại)

- Lần đầu chạy sẽ tải model Whisper (large-v3 khoảng 3 GB), cần mạng.
- Tool thử dùng card NVIDIA trước. Không dùng được thì tự chuyển sang CPU với model nhỏ (chậm hơn, kém chính xác hơn) và vẫn chạy tiếp.
- Nếu thấy chậm hoặc trong `du_lieu\clip\<số>\loi_thoai.json` ghi "Whisper lỗi", gửi mình dòng đó để mình hướng dẫn cài thư viện GPU.

### Khi AI hết lượt

Tool dừng mọi việc và hiện thông báo của Windows. Xử lý xong (chờ có lượt, đổi tài khoản, hoặc đổi sang AI kia trong `config.toml`) thì:

```powershell
python -m xuongvideo tiep-tuc
```

Sau đó chạy lại `phan-tich`: tool làm tiếp đúng clip đang dở.

## 7. Báo lỗi

Gửi cho mình lệnh đã gõ và khoảng 10 dòng cuối của lỗi là đủ.
