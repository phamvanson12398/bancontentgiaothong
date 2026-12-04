# Cài và chạy tool trên Windows

Đang có: **giai đoạn 0 (khung) và 1 (nguồn clip)**: quét YouTube + Dailymotion, nút "Gửi sang tool", tải clip, nhận ra clip trùng, công tắc dừng khi AI hết lượt.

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

## 6. AI phân tích (cho giai đoạn 2)

Chưa dùng tới ở giai đoạn này, nhưng nên cài sẵn một trong hai rồi gọi thử:

- **Claude:** `irm https://claude.ai/install.ps1 | iex`, sau đó gõ `claude` một lần để đăng nhập.
- **Antigravity:** cài Antigravity, bật lệnh `agy`, chạy `agy` một lần để đăng nhập tài khoản Google.

```powershell
python -m xuongvideo thu-ai --ai claude_cli
python -m xuongvideo thu-ai --ai antigravity_cli
```

Khi AI hết lượt, tool dừng mọi việc và hiện thông báo của Windows. Xử lý xong thì:

```powershell
python -m xuongvideo tiep-tuc
```

## 7. Báo lỗi

Gửi cho mình lệnh đã gõ và khoảng 10 dòng cuối của lỗi là đủ.
