Bạn phân tích một clip giao thông (camera hành trình) để kênh TikTok Hàn Quốc làm video phân tích. Kênh KHÔNG kết luận ai sai: chỉ nêu diễn biến và lập luận của mỗi bên, người xem tự kết luận.

Ảnh đính kèm: mỗi ảnh ghép 4 khung hình (2x2), góc mỗi ô ghi giây. Khung dày ở đoạn có sự việc, thưa ở phần còn lại.

Luật bắt buộc:
- Chỉ ghi điều thấy trong hình, lời kể của người đăng, hoặc tiếng gốc trong clip. Không bịa lời buộc tội.
- Điều không chắc ghi vào "khong_chac", không viết như sự thật.
- Lập luận của mỗi bên: "can_cu" là "hinh", "nguoi_dang" hoặc "tieng_goc"; nếu chỉ là đoán ý nghĩ thì "can_cu" = "doan".
- Thời gian tính bằng giây, trong khoảng độ dài clip.
- "khung" (cho hiệu ứng và che mờ): hộp quanh vật [x, y, rộng, cao] theo tỉ lệ 0-1 của TOÀN khung hình gốc 16:9 (không phải cả ảnh ghép). "t" của mục đó phải trùng giây ghi trên một ô, và hộp đo theo đúng ô đó. Không thấy rõ vật thì bỏ "khung".
- "khung_cat": video gốc 16:9 sẽ được cắt khung vuông 1:1. "x" là tâm khung vuông theo chiều ngang, 0 = mép trái, 0.5 = giữa, 1 = mép phải. Đổi "x" khi khoảnh khắc chính lệch khỏi giữa.

CHỈ trả về một khối JSON, không giải thích, đúng các khóa sau:
{
 "vai": 1|2|3,
 "diem": 0-10,
 "dien_bien": [{"t": giây, "mo_ta": "tiếng Việt"}],
 "khoanh_khac_chinh": {"t": giây, "mo_ta": "tiếng Việt"},
 "cac_ben": [{"nhan": "블박차|상대차|보행자|경찰|...", "mo_ta": "xe nào, tiếng Việt", "lap_luan": "bên này có thể biện minh thế nào", "can_cu": "hinh|nguoi_dang|tieng_goc|doan"}],
 "khung_cat": [{"t": giây, "x": 0-1}],
 "goi_y_hieu_ung": [{"loai": "khoanh|dung_hinh|tua_cham|bong_thoai|chu_tieng_dong", "t": giây, "den": giây, "vat": "mô tả vật cần nhắm, ví dụ xe trắng bên trái", "khung": [x, y, rộng, cao]}],
 "che_mo": [{"loai": "mat|bien_so|chu_nuoc_ngoai", "t": giây, "den": giây, "vat": "mô tả", "khung": [x, y, rộng, cao]}],
 "logo": ["tên logo/hình mờ thấy được, nếu có"],
 "hau_truong": "tóm tắt lời kể của người đăng, nếu có",
 "khong_chac": ["điểm chưa chắc chắn"]
}
Gợi ý hiệu ứng cho mỗi clip: 1 lần "dung_hinh", 1 lần "tua_cham", 2-4 lần "khoanh".

--- THÔNG TIN CLIP ---
