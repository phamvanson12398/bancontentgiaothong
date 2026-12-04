# Thiết kế tool làm video giao thông cho TikTok Hàn Quốc

Tài liệu ghi lại các quyết định đã chốt. Cập nhật mỗi khi chốt thêm phần mới.

## 1. Sản phẩm đầu ra

- 1 video dọc 9:16, dài khoảng 2–2,5 phút (trên 1 phút để đủ điều kiện quỹ thưởng TikTok), ghép từ 3 clip.
- Nền tảng đăng: **TikTok**, khán giả **người Hàn**, toàn bộ chữ và giọng là **tiếng Hàn**.
- Thanh tiêu đề tiếng Hàn cố định phía trên, clip ở giữa, phụ đề phía dưới.
- Kèm thư mục xuất cho CapCut (các clip đã cắt, giọng đọc, phụ đề `.srt`) và file caption, hashtag, danh sách nguồn.

### Công thức 3 clip

| Vị trí | Vai | Cảm xúc | Độ dài |
|---|---|---|---|
| Clip 1 | Tình huống tranh cãi, ai đúng ai sai | Tò mò → bức xúc | ~60–70 giây |
| Clip 2 | Clip hài, lồng chữ vui | Cười | ~30–40 giây |
| Clip 3 | Quả báo, kẻ xấu bị bắt hoặc phạt | Hả hê | ~40 giây |

Có câu nối giữa các clip, do AI viết sau khi biết đủ 3 clip.

## 2. Nguồn video (đã chốt)

- **Chỉ lấy từ châu Âu và Mỹ.**
- Tự quét: Reddit (r/IdiotsInCars, r/dashcam, r/roadrage, r/drivingUK, r/instantkarma, r/WinStupidPrizes, r/CarsBeingJerks), YouTube (từ khóa tiếng Anh, Đức, Ba Lan, Ý…, ưu tiên video mới).
- Dán link tay: TikTok, Instagram, Facebook.
- Hậu trường lấy từ tiêu đề, mô tả, bình luận của chính người đăng, và tin báo về vụ đó.
- Tự loại hoặc gắn nhãn đỏ:
  - clip có hình mờ ViralHog, Newsflare, Jukin, Storyful, Caters;
  - logo đài truyền hình, cảnh trực thăng của đài;
  - clip từ kênh Hàn;
  - cảnh máu me.
- Nhãn rủi ro: xanh (đã xin phép hoặc mua quyền), vàng (người thường), đỏ (loại).
- Lưu thông tin người đăng, có mẫu tin nhắn xin phép bằng tiếng Anh.

## 3. Âm thanh (đã chốt)

### Công cụ

- TTS: **OmniVoice** (k2-fsa, Apache-2.0), chạy trên máy người dùng có **GPU NVIDIA**.
- Whisper dùng để nghe lại và kiểm tra giọng đọc.

### Giọng dẫn

- **Nam.** Giọng do **AI mô tả** (ví dụ `male, young adult, moderate pitch`), sau đó **chốt thành giọng cố định của kênh**:
  1. Tạo 3–4 bản đọc thử tiếng Hàn theo mô tả.
  2. Whisper nghe lại, loại bản đọc sai hoặc lơ lớ.
  3. Người dùng nghe và chọn 1 bản.
  4. Lưu thành hồ sơ giọng (`VoiceClonePrompt` `.pt`). Từ đó mọi video dùng chế độ nhân bản cho ổn định.
- Lý do: chế độ mô tả giọng của OmniVoice chỉ huấn luyện bằng tiếng Trung và tiếng Anh, nên đọc tiếng Hàn có thể không ổn định. Chế độ nhân bản là chế độ ổn định nhất.

### Phong cách lời dẫn: phân tích, người xem tự kết luận

Cấu trúc mỗi clip:

1. Câu móc: "이 상황, 누구 잘못일까요?"
2. Tóm tình huống.
3. Chỉ điểm mấu chốt (khoanh đỏ, tua lại): "여기 보세요…"
4. Bóng thoại hai bên biện minh (giọng dẫn im lặng).
5. Phân tích:
   - phân tích những gì thấy được: hành vi của mỗi bên;
   - phần **"한국이었다면…"** so sánh với quy tắc giao thông Hàn Quốc.
6. **Không kết luận ai sai.** Kết bằng câu hỏi cho người xem: "여러분 생각은 어떠세요? 댓글로 알려주세요."

Quy tắc:

- Dùng giọng nhận định ("~로 보입니다", "이 부분이 핵심인데요"), không phán như tòa án, không đưa tỷ lệ lỗi.
- Phần so sánh luật Hàn chỉ dùng quy tắc phổ biến, chắc chắn. Chỗ nào AI không chắc thì đánh dấu để người dùng kiểm tra.
- Số và tên riêng viết sẵn bằng Hangul trong kịch bản (콜벳, 오백 미터) để đọc đúng.

### Bóng thoại

- **Chỉ hiện chữ, không đọc.** Đây là chỗ nhân vật tự biện minh, để người xem nhìn dễ hiểu.
- Mỗi bên một màu cố định, có nhãn tên (블박차, 상대차…), mũi nhọn chỉ về nhân vật.
- Ngắn (khoảng 15–20 chữ Hàn), hiện 2–3 giây, hai bên thay nhau. Có tiếng "pop" nhỏ khi hiện.
- Nội dung chỉ dựa trên hành động thấy trong clip, lời người đăng kể, hoặc lời thoại gốc. Không bịa lời buộc tội.
- Câu do AI suy đoán thì hiện kiểu "속마음" (tiếng lòng), phân biệt với lời thoại thật.

### Dàn diễn viên cố định

Tạo sẵn một lần bằng AI mô tả, chốt thành hồ sơ giọng:

`nam_tre`, `nam_trung_nien`, `nam_gia`, `nu_tre`, `nu_trung_nien`, `nu_gia`, `tre_em`, `canh_sat`, `thi_tham`

- Hiện dùng cho tiếng cười, câu cảm thán ngắn ở clip hài (có ký hiệu `[laughter]`).
- Có sẵn để sau này bật lồng tiếng cho bóng thoại.
- Câu quá ngắn (1–2 giây) luôn dùng hồ sơ giọng, vì OmniVoice tạo câu ngắn không có giọng mẫu sẽ không ổn định.

### Xử lý âm thanh

- Đọc từng câu riêng, mỗi câu có mốc thời gian theo kịch bản dựng.
- Câu dài hơn đoạn hình: tăng tốc tối đa khoảng 10–15%. Vẫn dài thì AI rút gọn câu rồi đọc lại.
- Whisper kiểm tra từng câu. Câu sai lệch nhiều thì tự đọc lại (tối đa 3 lần), rồi mới báo người dùng.
- Chuẩn hóa âm lượng cho TikTok, tự hạ nhạc nền khi có lời dẫn, giữ tiếng gốc ở đoạn kịch bản yêu cầu.

## 4. Chưa chốt

- Phần hình ảnh và hiệu ứng: kiểu phụ đề, khoanh đỏ, phóng to, làm mờ mặt và biển số, font chữ.
- Cách kiếm tiền và tài khoản TikTok: tự đăng hay bán video cho chủ kênh Hàn (liên quan điều kiện cư trú của quỹ thưởng TikTok).
- Giao diện tool: dòng lệnh hay trang web nhỏ.
