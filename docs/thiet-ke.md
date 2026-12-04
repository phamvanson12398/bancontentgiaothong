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
- **Tự quét (có API chính thức, miễn phí):**
  - **YouTube** (nguồn chính): YouTube Data API, key miễn phí, khoảng 10.000 điểm/ngày (một lần tìm = 100 điểm). Từ khóa tiếng Anh, Đức, Ba Lan, Ý, Pháp…
  - **Dailymotion** (nguồn phụ): API tìm kiếm công khai, nhiều clip camera hành trình châu Âu (Pháp, Đức, Ba Lan). Cùng bộ từ khóa, lọc theo độ dài và ngôn ngữ.
- **Gửi link tay** (nút "Gửi sang tool" trên trình duyệt, hoặc dán link): Reddit, TikTok, Instagram, Facebook, X.
  - Reddit không tự quét: API Reddit giờ phải được duyệt và không miễn phí cho việc thương mại; dùng trình duyệt tự động thì trái điều khoản Reddit, dễ bị khóa. Code vẫn chừa sẵn chỗ cắm Reddit API nếu sau này xin được key.
  - Gợi ý nơi lướt Reddit: r/IdiotsInCars, r/dashcam, r/roadrage, r/drivingUK, r/instantkarma, r/WinStupidPrizes, r/CarsBeingJerks.
  - Tool tự tải bằng yt-dlp, đọc tiêu đề và lời kể của người đăng, kiểm tra trùng, xếp vào hàng đợi như clip tự quét.
- Nguồn mua bản quyền khi cần (nhãn xanh): Newsflare, ViralHog, Storyful, Jukin; có ô dán link hoặc tải file lên.
- Hậu trường lấy từ tiêu đề, mô tả, bình luận của chính người đăng, và tin báo về vụ đó.
- Clip có hình mờ ViralHog, Newsflare, Jukin, Storyful, Caters, logo đài truyền hình, cảnh trực thăng của đài: **không loại**, gắn nhãn cam "có chủ bản quyền" để người dùng biết.
- Tự loại (nhãn đỏ): clip từ kênh Hàn, cảnh máu me.
- Nhãn rủi ro: xanh (đã xin phép hoặc mua quyền), vàng (người thường), cam (có chủ bản quyền, vẫn dùng được), đỏ (loại).
- Lưu thông tin người đăng, có mẫu tin nhắn xin phép bằng tiếng Anh.

### Quét nguồn: toàn thời gian, ưu tiên mới, bỏ qua clip đã làm

- **Quét toàn thời gian**, không giới hạn năm đăng.
- **Ưu tiên mới:** mỗi lần quét đi từ mới nhất về cũ dần.
  - Lần đầu: lấy clip mới nhất trước, rồi lùi dần về quá khứ.
  - Các lần sau: lấy phần mới đăng kể từ lần quét trước, rồi quét tiếp phần cũ từ mốc đã dừng.
  - Mỗi nguồn (từng từ khóa trên YouTube và Dailymotion) lưu 2 mốc: "mới nhất đã thấy" và "cũ nhất đã quét tới".
  - Hàng đợi phân tích xếp theo ngày đăng, mới trước.
- **Bỏ qua clip đã làm.** Mỗi clip có một trạng thái lưu vĩnh viễn trong cơ sở dữ liệu:

  | Trạng thái | Khi quét gặp lại |
  |---|---|
  | Đã dùng (nằm trong video đã xuất) | Bỏ qua, không tải, không phân tích |
  | Đã phân tích, chưa dùng | Không phân tích lại, giữ kết quả cũ để chọn bộ 3 |
  | Bị loại (đỏ hoặc người dùng loại) | Bỏ qua |
  | Mới | Tải về, đưa vào hàng đợi |

- **Nhận ra clip trùng**, kể cả khi cùng một clip được đăng lại ở nơi khác:
  1. Mã gốc của nền tảng (mã video YouTube, mã video Dailymotion, mã bài Reddit) và đường link đã chuẩn hóa.
  2. Link YouTube hoặc Streamable nằm trong bài Reddit: coi là cùng một clip.
  3. Dấu vân tay hình ảnh: so vài khung hình (perceptual hash) và độ dài. Giống nhau thì coi là trùng clip đã làm, kể cả khi bị cắt, đổi kích thước hoặc thêm logo.
  4. Trường hợp "gần giống" thì không tự bỏ, mà hiện cho người dùng xem hai clip cạnh nhau để quyết.
- Clip trùng mà bản mới nét hơn hoặc có thêm lời kể của người đăng: chỉ ghi thêm vào clip cũ, không tạo clip mới.
- Giới hạn cần biết khi code: YouTube có hạn mức API mỗi ngày, hết thì dừng quét YouTube và báo, các nguồn khác vẫn chạy; ngày hôm sau quét tiếp từ mốc đã dừng. Dailymotion giới hạn số lượt gọi, tool quét chậm vừa phải và chờ khi bị báo quá nhanh.

## 3. Âm thanh (đã chốt)

### Công cụ

- **Cần kiểm tra giấy phép:** code OmniVoice là Apache-2.0, nhưng có nguồn ghi trọng số model là CC-BY-NC 4.0 (không thương mại). Xem trang model trên Hugging Face trước khi đăng video kiếm tiền; nếu đúng thì đổi engine giọng (phần giọng đã tách riêng trong code).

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

## 4. Bố cục video (đã chốt)

![Bố cục mẫu](img/bocuc_mau.png)

Khung 1080×1920 (9:16), **nền trắng**:

| Vùng | Vị trí (px) | Nội dung |
|---|---|---|
| Khoảng trống trên | 0–140 | Để trống (thanh trạng thái, tab TikTok đè lên) |
| **Tiêu đề** | ~140–420 | 2 dòng tiếng Hàn, font đậm (Black Han Sans), **có màu nhấn** |
| **Video** | 470–1550 | Video gốc 16:9 → **cắt giữa thành 1:1** → 1080×1080 |
| Ghi nguồn | ~1590 | Chữ xám nhỏ: "영상 출처: …" |
| Vùng TikTok che | 1540–1920 | Caption, tên kênh: không đặt chữ quan trọng |

### Tiêu đề

- AI viết theo nội dung video, 2 dòng, mỗi dòng ≤ khoảng 12 chữ Hàn.
- Màu nhấn theo từ khóa:
  - dòng 1 màu đỏ;
  - dòng 2 màu vàng viền đen dày;
  - từ khóa chính đổi màu (đỏ hoặc cam).
- Cố định suốt video (như video mẫu).

### Video 1:1

- Mặc định **cắt chính giữa** khung 16:9.
- Lưu ý: cắt 1:1 bỏ mất khoảng 44% chiều ngang, nên vật quan trọng ở mép có thể bị mất. (Vòng khoanh đỏ trong ảnh mẫu chỉ đặt để minh họa vị trí.) Tool sẽ:
  - để AI kiểm tra khoảnh khắc chính có nằm trong khung cắt không;
  - nếu không, **dịch khung cắt sang trái hoặc phải** (lia mượt) chỉ ở đoạn đó.

### Phụ đề (giống video mẫu)

| Loại | Kiểu |
|---|---|
| Lời dẫn | Chữ trắng đậm trên hộp đen, từ khóa màu vàng, nằm phía dưới bên trong video |
| Lời thoại gốc (nếu giữ tiếng gốc) | Chữ vàng to viền đen |
| Bóng thoại nhân vật | Bóng đen bo góc, viền màu theo bên, nhãn tên màu (낚시꾼, 블박차…) |
| Clip hài | Nhãn tên màu + chú thích **hành động**, chữ đỏ nghiêng để nhấn |
| Tiếng động | Chữ to kiểu "빠~앙" |

- Mọi chữ tránh **cột phải khoảng 150px** (nút TikTok) và **vùng dưới 1540px**.
- Font: Black Han Sans (tiêu đề), Noto Sans KR đậm (phụ đề, bóng thoại). Cả hai đều có giấy phép OFL, dùng thương mại được.

## 5. AI phân tích video: chọn Antigravity hoặc Claude

- Code tool do Claude viết. **AI mà tool gọi để phân tích video: người dùng chọn 1 trong 2**, trong màn Cài đặt:

  | Lựa chọn | Lệnh gọi | Đăng nhập |
  |---|---|---|
  | **Antigravity** (`ai_provider = antigravity_cli`) | `agy -p "..."` (headless) | Tài khoản Google một lần trên máy, hoặc `GEMINI_API_KEY` |
  | **Claude** (`ai_provider = claude_cli`) | Claude Code CLI: `claude -p "..." --output-format json` | Tài khoản Claude (gói Pro/Max) một lần bằng lệnh `claude`, hoặc `ANTHROPIC_API_KEY` |

- Hai AI dùng chung một đầu vào, một mẫu JSON đầu ra và một bước kiểm tra, nên đổi AI không phải sửa phần nào khác của tool.
- Với Claude CLI:
  - khung hình lưu thành file ảnh trong thư mục clip, lời nhắc ghi đường dẫn để Claude tự mở bằng công cụ Read;
  - chỉ cho phép công cụ đọc file (`--allowedTools Read`), không cho chạy lệnh hay sửa file;
  - chọn được model trong Cài đặt (`--model`);
  - lấy phần `result` trong JSON trả về, rồi kiểm tra theo mẫu như với `agy`.
- Màn Cài đặt có nút **"Kiểm tra"** cho từng AI: gọi thử một lệnh nhỏ, báo đã đăng nhập chưa.
- Đổi AI giữa chừng: clip đã phân tích giữ nguyên kết quả, clip sau dùng AI mới. Mỗi kết quả ghi lại AI và model đã dùng.
- Đầu vào gửi cho AI: khung hình (2–4 khung/giây ở đoạn hành động), lời thoại từ Whisper, tiêu đề, mô tả và bình luận của người đăng.
- Đầu ra: JSON theo mẫu cố định, tool kiểm tra trước khi dùng. Gồm:
  - diễn biến, khoảnh khắc chính, điểm vai 1/2/3;
  - vị trí khung cắt 1:1 theo thời gian;
  - tiêu đề có màu nhấn;
  - lời dẫn phân tích + "한국이었다면…";
  - bóng thoại, mã giọng cho từng câu.
- **Xử lý tuần tự từng clip:** phân tích xong hoàn toàn một clip (gửi AI → nhận JSON → kiểm tra hợp lệ → lưu kết quả) rồi mới sang clip tiếp theo. Không gửi nhiều clip song song.
  - Mỗi lúc chỉ có một lệnh `agy` chạy, nên đỡ chạm giới hạn lượt dùng.
  - Kết quả từng clip lưu riêng (`phan_tich/<id_clip>.json`). Bị ngắt giữa chừng thì chạy lại sẽ bỏ qua clip đã xong.
  - Clip lỗi: thử lại tối đa 2 lần rồi đánh dấu lỗi, chuyển sang clip sau.
  - Hiện tiến độ: "Đang phân tích clip 3/40…".
- **Trong video cũng vậy:** mỗi clip trọn vẹn từ câu móc → phân tích → câu hỏi cho người xem, rồi mới chuyển sang clip sau. Không xen kẽ các clip.
- **Hết lượt AI đang dùng (hết token / hạn mức): báo và dừng tất cả.** Áp dụng cho cả Antigravity và Claude.
  - Nhận biết qua mẫu câu lỗi, danh sách để trong file cài đặt, sửa được:
    - `agy`: "quota", "rate limit", "429", "RESOURCE_EXHAUSTED";
    - `claude`: "usage limit", "rate_limit_error", "429", "credit balance is too low". Nếu lỗi có ghi giờ được dùng lại thì hiện giờ đó.
  - Lỗi "overloaded" (máy chủ bận) không phải hết lượt: chờ rồi thử lại như lỗi thường.
  - Dừng ngay **mọi hoạt động** của tool: hàng đợi phân tích, đọc giọng, dựng video. Không tự chuyển sang AI kia.
  - Clip đang làm dở không bị tính là lỗi, không trừ lượt thử lại; trạng thái được lưu để làm tiếp đúng chỗ.
  - Báo cho người dùng:
    - dải đỏ trên mọi màn hình;
    - thông báo hệ thống của máy, kèm âm báo;
    - ghi giờ dừng và clip đang dở.
  - Người dùng xử lý xong bấm **"Tiếp tục"**: tool gọi thử một lệnh nhỏ, được thì chạy tiếp từ chỗ dừng, vẫn hết lượt thì báo lại.
  - Nút "Chuyển sang Claude" (hoặc "Chuyển sang Antigravity") chỉ hiện khi AI kia đã đăng nhập, và chỉ chạy khi người dùng tự bấm.
- Cần kiểm tra khi code:
  - CLI có nhận file video trực tiếp không (mặc định gửi khung hình);
  - giới hạn lượt dùng của tài khoản;
  - điều khoản chạy tự động.

## 6. Hiệu ứng (đã chốt)

![Hiệu ứng mẫu](img/hieu_ung_mau.png)

| # | Hiệu ứng | Khi nào dùng | Cách làm |
|---|---|---|---|
| 1 | Khoanh vùng + mũi tên | Chỉ vật hoặc xe quan trọng | Vòng đỏ nét liền dày khoảng 9px, hiện bật 0,15 giây + tiếng "pop", giữ 1,5–3 giây, **bám theo vật đang chạy** |
| 2 | Dừng hình + phóng to | Khoảnh khắc chính, mỗi clip 1 lần | **Thời gian dừng do AI quyết theo từng video**, khớp với độ dài lời dẫn phân tích trong lúc dừng (giới hạn an toàn 1,5–6 giây), phóng mượt 1,5–2 lần vào vùng chính, chớp trắng + tiếng chụp ảnh, vòng chấm đỏ, nhãn "일시정지"; lời dẫn giải thích trong lúc dừng |
| 3 | Tua lại, làm chậm | Ngay sau khoảnh khắc chính | Tua ngược nhanh khoảng 0,3 giây, phát lại 0,5x kèm vòng khoanh, nhãn "◀◀ 다시 보기 0.5x" |
| 4 | Làm mờ mặt, biển số | Suốt video | Tự nhận diện mặt người và biển số rồi bám theo; **làm mờ kiểu mịn (Gaussian)** như video mẫu |
| 5 | Nền mờ + bóng thoại | Đoạn hai bên biện minh ở clip 1 | Dừng hình, làm mờ nền, bóng thoại hai bên thay nhau hiện |
| 6 | Chữ tiếng động | Còi, phanh, va chạm, chỗ hài | Chữ to viền đen (빠~앙, 끼익, 쾅, ㅋㅋ), rung nhẹ, kèm tiếng động tương ứng |
| 7 | Chuyển clip | Giữa các clip | Tiếng whoosh + phóng nhanh |

Cách tool đặt hiệu ứng:

- AI phân tích ghi trong kịch bản dựng: hiệu ứng gì, giây nào, nhắm vào vật nào (mô tả + khung ước lượng ở một khung hình).
- Tool dùng mô hình nhận diện (YOLO) để bắt đúng vật, rồi bộ bám theo để vòng khoanh và vùng mờ đi theo vật.
- Tọa độ tính theo khung đã cắt 1:1.
- Mật độ mỗi clip:
  - 1 lần dừng hình, 1 lần tua lại, 2–4 vòng khoanh;
  - không chồng lên phụ đề, bóng thoại, và vùng TikTok che.
- Che chữ gốc tiếng nước ngoài (phụ đề in sẵn) bằng dải mờ. **Không xóa hay che hình mờ, logo của chủ bản quyền.**

## 7. Chưa chốt

- Cách kiếm tiền và tài khoản TikTok: tự đăng hay bán video cho chủ kênh Hàn (liên quan điều kiện cư trú của quỹ thưởng TikTok).
- Giao diện tool: dòng lệnh hay trang web nhỏ.
