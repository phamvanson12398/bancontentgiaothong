# Cài và chạy tool trên Windows

Đang có:
- **Giai đoạn 0–1:** quét YouTube + Dailymotion, nút "Gửi sang tool", tải clip, nhận ra clip trùng, công tắc dừng khi AI hết lượt.
- **Giai đoạn 2:** AI phân tích từng clip (sàng lọc rồi phân tích đầy đủ), Whisper nghe lời thoại.
- **Giai đoạn 3:** ghép bộ 3 clip (duyệt 1), viết kịch bản tiếng Hàn kèm nghĩa tiếng Việt (duyệt 2).
- **Giai đoạn 4:** giọng đọc OmniVoice: tạo giọng kênh và dàn diễn viên, đọc từng câu, Whisper nghe lại, khớp thời gian.
- **Giai đoạn 5:** dựng video 9:16 (tiêu đề, khung 1:1 có lia, phụ đề, bóng thoại, 7 hiệu ứng, làm mờ, trộn âm), xuất MP4 + thư mục CapCut + caption.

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

## 3. Tạo môi trường Python riêng

Tool có môi trường Python riêng ở thư mục `.venv` trong thư mục tool. Thư viện chỉ cài vào đó, không đụng tới Python chung của máy hay các tool khác, nên không xung đột.

**Cách dễ:** bấm đúp **`cai_dat.bat`**. File này:
- tìm Python 3.12 (hoặc 3.11) và tạo `.venv`;
- cài mọi thư viện trong `requirements.txt` vào `.venv`;
- tạo `config.toml` nếu chưa có.

Chạy lại bao nhiêu lần cũng được. Muốn làm lại từ đầu: xoá thư mục `.venv` rồi bấm đúp `cai_dat.bat`.

`chay_giao_dien.bat` cũng tự làm việc này: chưa có `.venv` thì tự tạo; sau `git pull` mà danh sách thư viện đổi thì tự cập nhật.

**Cách gõ lệnh (nếu muốn):**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Nếu báo lỗi "running scripts is disabled", chạy một lần lệnh sau rồi kích hoạt lại:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Mỗi lần mở PowerShell mới để gõ lệnh `python -m xuongvideo ...`, chạy lại `.venv\Scripts\Activate.ps1` trước. Dùng file `.bat` thì không cần.

## 4. Khởi tạo và điền key YouTube

```powershell
python -m xuongvideo khoi-tao
notepad config.toml
```

Lấy key YouTube (miễn phí):
1. Vào console.cloud.google.com, tạo một project.
2. Tìm "YouTube Data API v3", bấm **Enable**.
3. Vào **Credentials** → **Create credentials** → **API key**.
4. Mở giao diện web, vào trang **Cài đặt** → ô **Key YouTube**, dán key rồi bấm **Lưu**. (Hoặc dán vào dòng `api_key = ""` trong `config.toml`. Key nhập trên giao diện được ưu tiên.)

Trong `config.toml` bạn cũng sửa được từ khóa tìm kiếm, độ dài clip, danh sách chủ bản quyền, chọn AI.

## 5. Dùng

| Việc | Lệnh |
|---|---|
| Quét YouTube và Dailymotion | `python -m xuongvideo quet` |
| Chỉ quét một nguồn | `python -m xuongvideo quet --nguon dailymotion` |
| Thêm link tay | `python -m xuongvideo them "https://www.reddit.com/r/..."` |
| Tải clip mới (mới đăng trước) và kiểm tra trùng | `python -m xuongvideo tai --so 20` |
| Xem tình hình | `python -m xuongvideo trang-thai` |
| Mở giao diện web (có nút "Gửi sang tool") | `python -m xuongvideo giao-dien` |

Mỗi lần `quet`: lấy clip mới đăng kể từ lần trước, rồi lùi thêm vài trang về quá khứ. Chạy nhiều lần thì lùi dần tới hết lịch sử. Clip đã có (đã dùng, đã phân tích, bị loại) thì bỏ qua.

**Lọc clip không phải giao thông (không tốn AI):** clip tự quét phải có ít nhất một từ về xe, đường trong tiêu đề, mô tả hoặc thẻ (`tu_giao_thong` trong `config.toml`, mục `[nhan]`). Có từ như game, GTA, BeamNG, nhạc, trailer trong tiêu đề hoặc thẻ (`tu_khong_lien_quan`) thì loại. YouTube bỏ thể loại Âm nhạc và Trò chơi; Dailymotion bỏ chuyên mục nhạc, game, trẻ em, phim ngắn. Clip bị loại vẫn nằm trong danh sách với lý do, để lần sau không quét lại. Mỗi lần quét hoặc tải, tool lọc lại cả hàng đợi cũ. Link bạn tự gửi thì không bị lọc.

Thấy clip linh tinh lọt qua: thêm từ trong tiêu đề của nó vào `tu_khong_lien_quan`. Thấy từ khóa tìm kiếm nào hay ra rác: sửa `tu_khoa` cho cụ thể hơn (vd `road rage` → `road rage dashcam`).

Clip tải về nằm ở `du_lieu\clip\<số>\video.mp4`.

### Nút "Gửi sang tool"

1. Chạy `python -m xuongvideo giao-dien`, để cửa sổ đó mở. Trình duyệt tự mở `http://127.0.0.1:8765/`.
2. Vào trang **Nguồn clip**.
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

## 7. Bộ 3 và kịch bản (giai đoạn 3)

### Duyệt 1: chọn bộ 3

```powershell
python -m xuongvideo bo-ba de-xuat
python -m xuongvideo bo-ba chon 2
```

- Tool tự ghép tối đa 3 bộ từ các clip đã phân tích: clip 1 tranh cãi, clip 2 hài, clip 3 quả báo. Bộ được chấm theo điểm AI, tổng độ dài gần 2–2,5 phút, clip nhãn cam bị trừ điểm nhẹ. Bước này không tốn token.
- Muốn thay một clip: `python -m xuongvideo bo-ba doi <số bộ> <vị trí 1|2|3> <số clip>`.
- Clip đã nằm trong bộ đã chọn sẽ không được đề xuất lại.

### Duyệt 2: kịch bản

```powershell
python -m xuongvideo kich-ban viet 2
```

- AI viết cả video trong một lần gọi, chỉ gửi chữ (bản phân tích), không gửi hình.
- Tool tự kiểm tra luật: lời dẫn không kết luận ai sai, câu đọc không có chữ số hay chữ Latin, bóng thoại không quá 20 chữ, tiêu đề mỗi dòng không quá 12 chữ, clip 1 kết bằng câu hỏi. Sai thì tự nhờ AI sửa.
- Mở file `du_lieu\kich_ban\kich_ban_<số>.md` để đọc: từng câu tiếng Hàn kèm nghĩa tiếng Việt. Câu cần kiểm tra có dấu ⚠, danh sách ở đầu file.

Sửa câu:

```powershell
python -m xuongvideo kich-ban sua 1 --cau 1.3 --noi-dung "nói nhẹ nhàng hơn, bớt khẳng định"
python -m xuongvideo kich-ban sua-tay 1 --cau 1.3 --noi-dung "삼 초 전에 신호를 켰습니다." --nghia "Bật xi nhan trước 3 giây."
```

- `sua`: nhờ AI sửa, chỉ gửi câu đó và vài câu xung quanh (tốn rất ít token).
- `sua-tay`: bạn tự gõ câu mới; tool vẫn kiểm tra luật trước khi lưu.

Ổn rồi thì duyệt:

```powershell
python -m xuongvideo kich-ban duyet 1
```

## 8. Giọng đọc (giai đoạn 4)

### Cài (một lần, cần card NVIDIA)

Cách dễ: mở PowerShell trong thư mục tool, chạy `.\cai_dat.bat gpu`. PyTorch và OmniVoice được cài vào `.venv` của tool.

Hoặc gõ tay (đã kích hoạt `.venv`):

```powershell
pip install torch==2.8.0+cu128 torchaudio==2.8.0+cu128 --extra-index-url https://download.pytorch.org/whl/cu128
pip install omnivoice
```

Lần đầu chạy sẽ tải model OmniVoice (vài GB).

### Tạo giọng kênh và dàn diễn viên (làm một lần)

```powershell
python -m xuongvideo giong tao-mau dan_nam
python -m xuongvideo giong chon dan_nam 2
```

- `tao-mau` đọc thử câu mẫu tiếng Hàn 4 lần theo mô tả giọng (sửa mô tả trong `config.toml`, mục `[giong.mo_ta]`). File nằm ở `du_lieu\giong\mau\`. Whisper chấm từng bản, bản nào nghe sai nhiều sẽ được ghi chú nên bỏ.
- Nghe các file rồi `chon <tên> <số mẫu>`: tool lưu thành hồ sơ giọng cố định (`du_lieu\giong\dan_nam.pt`). Từ đó mọi video dùng đúng giọng này.
- Tạo cả dàn diễn viên một lần: `python -m xuongvideo giong tao-mau tat-ca`, rồi `chon` từng giọng.
- Xem giọng nào đã có hồ sơ: `python -m xuongvideo giong xem`.

### Đọc kịch bản

```powershell
python -m xuongvideo doc 1
```

- Chỉ đọc kịch bản đã duyệt. Mỗi câu đọc riêng, lưu ở `du_lieu\giong_doc\kb_<số>\<số câu>.wav`.
- Whisper nghe lại từng câu. Sai quá 15% thì đọc lại, tối đa 3 lần; vẫn sai thì báo bạn nghe lại.
- Câu dài hơn chỗ trống trong video: tăng tốc tối đa 15%. Vẫn dài thì AI rút gọn câu đó (chỉ gửi câu đó, rất ít token) rồi đọc lại.
- Tắt giữa chừng rồi chạy lại: câu đã đọc không đọc lại. Sửa câu nào trong kịch bản thì chỉ câu đó được đọc lại.
- AI hết lượt thì việc đọc giọng cũng dừng theo, như các bước khác.

## 9. Dựng video (giai đoạn 5)

Cần đã duyệt kịch bản và đã chạy `doc` (đọc giọng).

```powershell
python -m xuongvideo dung 1 --den 30
python -m xuongvideo dung 1
```

- `--den 30`: dựng thử 30 giây đầu để xem nhanh (file `xem_thu.mp4`), không đánh dấu clip là đã dùng.
- Không có `--den`: dựng cả video. Kết quả ở `du_lieu\xuat\video_kb_<số>\`:
  - `video.mp4`: 1080×1920, nền trắng, âm lượng chuẩn TikTok (-14 LUFS);
  - `capcut\`: 3 đoạn clip đã cắt, các file giọng, phụ đề `loi_dan.srt` để sửa tiếp trong CapCut nếu muốn;
  - `caption.txt`: caption, hashtag và danh sách nguồn (để bạn lưu, không đăng).
- Dựng xong, 3 clip được đánh dấu "đã dùng": các lần quét sau sẽ bỏ qua, kể cả khi clip đó bị đăng lại ở nơi khác.

Những gì tool làm trong video:
- Tiêu đề 2 dòng cố định (dòng 1 đỏ, dòng 2 vàng viền đen, từ nhấn đổi màu), dòng "출처" nhỏ dưới video.
- Khung vuông 1:1 lia theo vị trí AI chỉ, lia mượt.
- Phụ đề lời dẫn (chữ trắng trên hộp đen), bóng thoại (viền màu theo bên, nhãn tên, 속마음 cho câu đoán ý), thoại gốc (chữ vàng), chú thích hành động (chữ đỏ nghiêng), chữ tiếng động.
- Khoanh đỏ + mũi tên bám theo vật, có tiếng "pop".
- Dừng hình: chớp trắng, tiếng chụp ảnh, phóng to vào vật, vòng nét đứt, nhãn "일시정지".
- Tua lại 0.5x với nhãn "◀◀ 다시 보기 0.5x".
- Làm mờ mịn biển số/mặt (bám theo vật), dải mờ che phụ đề nước ngoài.
- Chuyển clip bằng tiếng whoosh và phóng nhanh.
- Âm thanh: tiếng gốc tự hạ khi có lời dẫn, tắt khi dừng hình/tua; nhạc nền nếu bạn điền `nhac_nen` trong `config.toml`.

Tuỳ chọn trong `config.toml`, mục `[dung]`: `crf` (chất lượng), `preset` (tốc độ dựng), `nhac_nen`, `tu_dong_lam_mo_mat`.

Nếu có cài `ultralytics` (`pip install ultralytics`), tool dùng YOLO để chỉnh hộp khoanh cho khớp xe/người chính xác hơn. Không cài vẫn chạy được.

## 10. Giao diện web (giai đoạn 6)

Mọi bước ở trên đều bấm được trên giao diện, không cần gõ lệnh.

```powershell
python -m xuongvideo giao-dien
```

Hoặc bấm đúp file **`chay_giao_dien.bat`** trong thư mục tool (không cần kích hoạt `.venv`; có thể tạo lối tắt ra Desktop: chuột phải → Send to → Desktop).

Trình duyệt tự mở `http://127.0.0.1:8765/`. Để cửa sổ đen mở suốt lúc dùng; đóng nó là tắt tool. Muốn không tự mở trình duyệt thì thêm `--khong-mo`; đổi cổng thì thêm `--cong 9000`.

| Trang | Làm gì |
|---|---|
| Bảng điều khiển | Số clip từng trạng thái, 6 nút làm từng bước, nhật ký đang chạy |
| Nguồn clip | Quét, tải, dán link tay, nút "Gửi sang tool", mốc quét từng từ khóa, danh sách clip |
| Phân tích | Chạy AI phân tích, xem kết quả từng clip, loại hoặc trả clip về hàng đợi |
| Chọn bộ 3 | Đề xuất bộ 3, chọn một bộ, đổi một clip trong bộ |
| Kịch bản | Viết kịch bản, sửa từng câu bằng AI hoặc sửa tay, duyệt. Câu cần bạn kiểm tra tô vàng |
| Giọng | Tạo mẫu giọng, nghe thử, chọn mẫu cho từng giọng |
| Xuất và lịch sử | Đọc giọng, dựng thử 30 giây, dựng cả video, xem video đã xuất |
| Cài đặt | Chọn AI (Antigravity hoặc Claude), bấm Kiểm tra để thử AI. Cài đặt khác sửa trong `config.toml` |

- Mỗi lúc tool chạy **một việc**. Đang chạy thì bấm việc khác sẽ báo "đang bận".
- **Khi AI hết lượt:** một dải đỏ hiện trên mọi trang, ghi AI nào hết lượt và clip nào đang dở (đã lưu). Bấm **Tiếp tục** khi đã có lượt lại, hoặc **Chuyển sang Claude/Antigravity** để làm tiếp bằng AI kia. Lúc dải đỏ còn hiện thì tool không nhận việc mới.
- AI chọn trên giao diện được nhớ lại, và các lệnh dòng lệnh cũng dùng AI đó (trừ khi gõ `--ai`).

## 11. Lỗi hay gặp

**Tải Dailymotion báo "The extractor is attempting impersonation, but none of these impersonate targets are available"**

yt-dlp cần thêm thư viện `curl_cffi` để tải Dailymotion. Tắt tool, rồi chạy trong thư mục tool:

Cách dễ nhất: bấm đúp `cai_dat.bat` (cài lại đủ thư viện vào `.venv`). Hoặc:

```powershell
.venv\Scripts\python.exe -m pip install -U "yt-dlp[default,curl-cffi]"
```

Mở lại tool, vào **Nguồn clip** → bấm **Tải lại clip lỗi** (hoặc `python -m xuongvideo tai --thu-lai-loi`). Từ bản này, gặp lỗi đó tool dừng ngay và giữ clip trong hàng đợi, không đánh dấu hỏng cả loạt nữa.

**Nhiều clip tải lỗi vì đã bị xoá hoặc để riêng tư:** bình thường, tool bỏ qua và tải clip tiếp theo.

## 12. Báo lỗi

Gửi cho mình lệnh đã gõ và khoảng 10 dòng cuối của lỗi là đủ.
