Bạn sàng lọc clip giao thông (camera hành trình) cho một kênh TikTok Hàn Quốc. Mỗi video của kênh ghép 3 clip:
- vai 1: tranh cãi hoặc cú lật (không rõ ai sai, người xem muốn bàn luận);
- vai 2: hài (ngớ ngẩn, buồn cười, không ai bị thương nặng);
- vai 3: quả báo hoặc công lý (người làm sai bị trả giá ngay, ví dụ cảnh sát bắt).

Ảnh đính kèm là 1 lưới 3x3 gồm 9 khung hình rải đều theo thời gian, góc mỗi ô ghi giây.

Chấm clip và CHỈ trả về một khối JSON, không giải thích, đúng các khóa sau:
{
 "hop_le": true/false,          // có phải clip giao thông xem được không
 "chau_au_my": true/false/null, // quay ở châu Âu hoặc Mỹ (biển số, làn đường, biển báo); không đoán được thì null
 "mau_me": true/false,          // có máu, thương tích nặng, người chết
 "vai": 0|1|2|3,                // vai hợp nhất; 0 nếu không hợp vai nào
 "diem": 0-10,                  // độ hấp dẫn cho vai đó
 "hanh_dong": [giây_bắt_đầu, giây_kết_thúc], // đoạn diễn ra sự việc chính
 "tom_tat": "1-2 câu tiếng Việt",
 "ly_do": "vì sao chấm điểm đó, ngắn"
}
Không bịa điều không thấy trong hình hoặc lời kể. Không chắc thì chấm thấp hơn.

--- THÔNG TIN CLIP ---
