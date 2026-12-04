# Kế hoạch code tool

Tài liệu gốc về tính năng là `docs/thiet-ke.md`. File này chỉ nói **code theo thứ tự nào** và **tiết kiệm token ra sao**.

"Token" ở đây có 2 loại, cần tiết kiệm cả hai:
- **Token lúc chạy tool:** lượt dùng Antigravity hoặc Claude mỗi khi phân tích clip. Loại này tốn hằng ngày, nên quan trọng nhất.
- **Token lúc viết code:** lượt dùng của Claude Code khi viết tool. Loại này chỉ tốn một lần.

## 1. Nguyên tắc chung

1. **Việc gì máy tự làm được thì không gọi AI.** Lọc clip, tìm trùng, cắt cảnh, nghe lời thoại (Whisper), tìm xe và người (YOLO), đặt hiệu ứng: tất cả chạy trên máy, không tốn token.
2. **AI chỉ xem clip một lần.** Kết quả lưu lại. Không bao giờ gửi lại cùng một clip với cùng một lời nhắc.
3. **Gửi ít mà đúng.** Gửi khung hình nhỏ, chọn lọc, đúng đoạn có hành động. Không gửi cả video.
4. **Viết kịch bản chỉ dùng chữ.** Lúc đó AI đã xem clip rồi, nên chỉ gửi lại bản tóm tắt dạng JSON, không gửi hình nữa.
5. **Mỗi bước chạy riêng được và làm tiếp được.** Mỗi bước đọc và ghi trạng thái trong SQLite, nên dừng ở đâu chạy tiếp ở đó (khớp với quy tắc hết lượt).

## 2. Tiết kiệm token lúc chạy

### 2.1. Lọc trước, không cần AI

Clip nào bị loại ở bước này thì không tốn token nào:
- độ dài từ 10 giây đến 3 phút; độ phân giải tối thiểu 480p;
- trùng clip đã làm (mã gốc, link, dấu vân tay hình ảnh) thì bỏ;
- kênh Hàn thì loại; từ khóa máu me trong tiêu đề hoặc bình luận thì loại;
- điểm sơ bộ theo lượt upvote hoặc lượt xem, độ mới, độ dài; chỉ lấy phần điểm cao lên trước.

### 2.2. Phân tích 2 tầng

| Tầng | Gửi gì | Hỏi gì | Ước lượng |
|---|---|---|---|
| **A. Sàng lọc** (mọi clip qua bước 2.1) | 1 ảnh lưới 3×3 gồm 9 khung hình nhỏ, tiêu đề, 3 bình luận đầu của người đăng, lời thoại rút gọn | Clip hợp vai nào (1, 2, 3)? Điểm? Đoạn hành động từ giây nào tới giây nào? Có máu me không? | khoảng 2–3 nghìn token |
| **B. Phân tích đầy đủ** (chỉ clip điểm cao ở tầng A, khoảng 30%) | Khung hình 2–4 khung/giây **chỉ trong đoạn hành động** tầng A chỉ ra, phần còn lại 1 khung/3 giây; ghép 4 khung/ảnh, có ghi giây; cỡ ảnh nhỏ | Diễn biến, khoảnh khắc chính, khung cắt 1:1, bóng thoại, gợi ý hiệu ứng (giây + mô tả vật) | khoảng 10–20 nghìn token |
| **C. Viết kịch bản** (chỉ 3 clip đã được duyệt) | Chỉ JSON của tầng B, không hình | Tiêu đề, lời dẫn tiếng Hàn, bóng thoại, mã giọng | khoảng 3–5 nghìn token |

So với gửi thẳng mọi clip ở mức đầy đủ, cách này tiết kiệm khoảng 60–70% token. Con số chính xác sẽ đo thật ở giai đoạn 2.

### 2.3. Các mẹo khác

- **Lời nhắc cố định đặt đầu, phần thay đổi đặt cuối.** Phần đầu giống hệt nhau giữa các clip, giúp AI dùng bộ nhớ đệm (Claude có prompt caching).
- **Mẫu JSON gọn:** tên trường ngắn, yêu cầu "chỉ trả JSON, không giải thích".
- **JSON sai thì chỉ sửa JSON:** gửi lại lỗi kèm đoạn JSON hỏng, không gửi lại hình.
- **Sửa một câu thì chỉ gửi câu đó** và vài câu xung quanh, không gửi cả kịch bản.
- **Hiệu ứng:** AI chỉ nói "giây 12,4, khoanh xe trắng". YOLO và bộ theo dõi tự tìm vị trí trên hình, nên AI không phải trả tọa độ từng khung.
- **Lời thoại:** Whisper chạy trên máy. Đoạn chỉ có nhạc hoặc tiếng ồn thì bỏ, không gửi.
- **Claude CLI:** chạy trong một thư mục trống (không có CLAUDE.md, không bật MCP), chỉ cho phép công cụ Read, giới hạn số lượt (`--max-turns`). Cần thử thêm: gửi ảnh thẳng qua `--input-format stream-json` để khỏi tốn lượt đọc file.
- **Đếm token:** mỗi lần gọi AI ghi lại số token (nếu CLI trả về), hiện trên Bảng điều khiển: hôm nay đã dùng bao nhiêu, trung bình mỗi clip bao nhiêu.
- **Phiên bản lời nhắc:** mỗi kết quả lưu kèm phiên bản lời nhắc. Sửa lời nhắc không làm mất kết quả cũ; chỉ phân tích lại khi bạn bấm.

## 3. Cấu trúc code

```
tool/
  config.toml              cài đặt: AI đang dùng, model, mẫu lỗi hết lượt, nguồn quét
  app/
    db.py                  SQLite: clip, phan_tich, bo_ba, kich_ban, cau, giong, video, moc_quet
    pause.py               công tắc dừng chung: mọi bước hỏi trước khi làm
    sources/               youtube.py, dailymotion.py, manual.py (link gửi tay + nút trình duyệt), reddit.py (chỉ chỗ cắm, tắt sẵn), dedupe.py (mã gốc + phash)
    media/                 download.py (yt-dlp), frames.py (cắt cảnh, ảnh lưới), whisper.py
    ai/
      base.py              giao diện chung: analyze(prompt, images) -> JSON
      agy.py               gọi `agy -p`
      claude_cli.py        gọi `claude -p`
      fake.py              AI giả, trả JSON mẫu: để thử tool không tốn token
      quota.py             nhận biết hết lượt theo mẫu câu lỗi
      prompts/             triage.md, full.md, script.md, schema/*.json
    pick.py                ghép bộ 3
    voice/                 omnivoice.py, cast.py, check.py (Whisper đối chiếu)
    render/                layout.py (PIL: tiêu đề, phụ đề), crop.py, effects/*.py, track.py (YOLO), mix.py, export.py
    web/                   FastAPI + HTML theo các màn đã vẽ
  cli.py                   chạy từng bước: scan, analyze, pick, script, voice, render
  tests/                   clip mẫu 5–10 giây, JSON mẫu
```

Dựng video dùng FFmpeg cộng với ảnh phủ vẽ bằng PIL. Hiệu ứng cần vẽ theo từng khung (khoanh, làm mờ theo vật) dùng OpenCV. MoviePy chậm nên chỉ dùng nếu thật cần.

## 4. Thứ tự code (6 giai đoạn)

**Tiến độ:** GĐ 0, 1, 2, 3, 4 đã có code và test (GĐ 4 test bằng engine giọng giả; OmniVoice thật cần thử trên máy có GPU) (gói `xuongvideo/`, hướng dẫn chạy ở `docs/cai-dat-windows.md`).

Mỗi giai đoạn chạy được bằng dòng lệnh và có kết quả xem được ngay, rồi mới sang giai đoạn sau. Giao diện web làm sau cùng, khi các bước đã chạy ổn.

| GĐ | Làm gì | Xong khi |
|---|---|---|
| **0. Khung** | Cấu trúc thư mục, `config.toml`, SQLite, công tắc dừng, lớp AI chung + AI giả, nhận biết hết lượt | Chạy thử cả chuỗi với AI giả; giả lập lỗi hết lượt thì mọi bước dừng, bấm tiếp tục thì chạy tiếp đúng chỗ |
| **1. Nguồn** | Quét YouTube và Dailymotion (toàn thời gian, mới trước, 2 mốc mỗi nguồn), nút "Gửi sang tool" và dán link tay, tải bằng yt-dlp, tìm trùng, gắn nhãn | Quét 2 lần liền: lần 2 chỉ lấy clip mới, bỏ qua clip đã có |
| **2. Phân tích** | Cắt khung hình, ảnh lưới, Whisper, tầng A và B, gọi `agy` và `claude`, chạy từng clip một | Phân tích 10 clip thật; ghi số token mỗi clip; tắt giữa chừng rồi chạy lại không phân tích lại clip đã xong |
| **3. Bộ 3 + kịch bản** | Ghép bộ 3, tầng C, kiểm tra luật (không kết luận ai sai, bóng thoại có căn cứ, chữ số viết bằng Hangul) | Ra 1 kịch bản đủ 3 clip, đọc được bản dịch tiếng Việt |
| **4. Giọng** | OmniVoice: tạo giọng dẫn và dàn diễn viên, đọc từng câu, Whisper đối chiếu, chỉnh tốc độ | Đọc xong 1 kịch bản, mỗi câu khớp chữ |
| **5. Dựng** | Bố cục 9:16, khung 1:1 có lia, tiêu đề, phụ đề, 7 hiệu ứng, che mặt và biển số, trộn âm, xuất file | Ra 1 video hoàn chỉnh, so với video mẫu |
| **6. Giao diện web** | Các màn đã vẽ: Bảng điều khiển, Nguồn clip, Phân tích, Chọn bộ 3, Kịch bản, Cài đặt; dải đỏ khi hết lượt | Làm trọn một video chỉ bằng giao diện |

Nếu muốn sớm có video để xem, có thể làm GĐ 5 với kịch bản viết tay trước GĐ 4.

## 5. Tiết kiệm token lúc viết code

- File `CLAUDE.md` ngắn ở gốc repo: luật chung, lệnh chạy test, chỗ để tài liệu. Claude không phải đọc lại cả `thiet-ke.md` mỗi lần.
- **Mỗi phiên làm một giai đoạn** (hoặc một phần của giai đoạn). Xong thì commit, phiên sau bắt đầu từ commit đó.
- **AI giả và clip mẫu ngắn** để chạy test, không gọi AI thật khi kiểm tra code.
- Code chia file nhỏ (dưới khoảng 300 dòng), sửa chỗ nào đọc chỗ đó.
- Khi báo lỗi cho Claude: dán vài dòng cuối của lỗi, không dán cả log dài.
- Mọi quyết định mới ghi vào `thiet-ke.md` để khỏi bàn lại.

## 6. Bạn cần chuẩn bị

Phần chạy trên GPU (OmniVoice, Whisper bản lớn, YOLO) phải thử trên máy của bạn. Máy chủ đám mây nơi mình viết code không có GPU và còn chặn tải model Whisper. Những phần còn lại mình viết và thử được ở đây.

- [ ] Hệ điều hành của máy có card NVIDIA (Windows hay Linux)
- [ ] Python 3.11, FFmpeg, driver NVIDIA và CUDA
- [ ] `agy` và/hoặc `claude` đã cài và đăng nhập
- [ ] Key YouTube Data API (miễn phí, tạo trong Google Cloud Console). Dailymotion không cần key cho tìm kiếm công khai
- [ ] OmniVoice chạy được trên máy (mình sẽ viết hướng dẫn cài ở GĐ 4)

Giai đoạn 0 và 1 có thể bắt đầu ngay, chưa cần mấy thứ trên ngoại trừ key YouTube.
