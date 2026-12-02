# Kiểm toán 10 nguồn

Mỗi dòng trong lock ghim nhánh mặc định và commit đọc được từ Git. Đường dẫn bên trong mỗi mục là các blob đã kiểm tra. SHA-256 được tính trên byte gốc do Git trả về. Đọc README, metadata, workflow CI và script đại diện khi repo cung cấp các file đó. OpenAI không có workflow CI gốc trong phần được kiểm tra; Superpowers dùng script đóng gói riêng cho Codex.

| Nguồn | Quan sát chi phối thiết kế | Phân loại nhập |
| --- | --- | --- |
| openai/plugins | Catalog và plugin creator xác nhận cách tổ chức marketplace. Tài liệu chính thức hiện hành xác nhận định dạng portable ưu tiên. | Reference. Chưa xác nhận license chung tại root. |
| mattpocock/skills | Domain modeling bám từ vựng dự án, interface có thể kiểm tra, chia lát triển khai có giá trị. | Reference, MIT tại root. |
| obra/superpowers | Phân rã, vòng lặp test, khoanh vùng nguyên nhân và xác minh bằng lệnh thực. | Reference, MIT. |
| addyosmani/agent-skills | Gate theo tác động API, accessibility, security phòng thủ, hiệu năng, CI và vận hành. | Reference, MIT. |
| mvanhorn/last30days-skill | Discovery theo cửa sổ thời gian, chia provider, đánh giá cộng đồng riêng và ghi giới hạn. | Reference, MIT. |
| Imbad0202/academic-research-skills-codex | Tìm và sàng lọc tài liệu, phân vai phản biện, trích xuất, bài viết và giao bằng chứng. | Reference, CC BY-NC 4.0 tại root và trong phần ARS đã kiểm tra. |
| Orchestra-Research/AI-Research-SKILLs | Chọn model, huấn luyện/suy luận, baseline, đánh giá và tài nguyên. | Reference, MIT tại root. |
| Graphify-Labs/graphify | Tách index với truy vấn tác động và kiểm tra mã gốc. Phiên bản v8 được ghim công bố Apache-2.0 tại root và có notice MIT riêng. | Reference. |
| OthmanAdi/planning-with-files | Ba tài liệu, checkpoint, tiếp tục và cô lập task. | Reference, MIT. |
| affaan-m/ECC | Chẩn đoán harness, xác minh khả năng, thu gọn context và regression. | Reference, MIT tại root. |

Xem [coverage](capability-coverage.md) cho trạng thái năng lực, lý do gộp/loại trừ và checks. Không có upstream installer, template, patch hoặc blob upstream trong bản phát hành. Các endpoint tìm kiếm công khai là dependency tùy chọn do ta gọi trực tiếp.
