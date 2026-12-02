# Xác nhận bản Full 1.1.0-full.7

Phạm vi nghiệm thu là plugin Engineering & Research từ 10 nguồn trên Windows với Codex CLI 0.171.0-alpha.13.2. Mã nguồn và công cụ build được phát hành trên GitHub. ZIP Full chỉ dùng cục bộ theo giấy phép từng nguồn.

## Kết quả

- 1.049/1.049 skill đạt đối chiếu SHA-256 nguồn, nội dung hướng dẫn, tên và mô tả sau khi phân tích YAML. Codex khám phá thêm một điểm vào điều phối.
- 910 skill đủ điều kiện tự chọn qua 1.067 phép tra theo giai đoạn bằng truy vấn dựng từ tên. 1.065 lần đứng đầu và cả 1.067 nằm trong ba ứng viên. 139 skill dùng khi gọi trực tiếp.
- Trên máy thử, trung vị thời gian tra trong Python là 2,02 ms và phân vị 95 là 3,80 ms (trung bình theo giai đoạn của mỗi skill; chưa tính khởi động Python hay thời gian model). 101 route có điều kiện qua kiểm tra chuyên môn và quyền. Trình duyệt Chrome đã kiểm tra tìm kiếm, sao chép, phân trang và giao diện hẹp.
- 35 bài kiểm thử mã nguồn đạt. Hai lần build từ cùng Git object cho SHA-256 `6ba8dd26d8c2ab2a30fa9dea60d572d0d92fb9ac5377d61107c508870243441d`.

| Ca Codex thực tế | Trạng thái | Giây | Input tokens Full.6 → Full.7 |
|---|---|---:|---:|
| engineering | pass | 37.3 | 184504 → 222675 |
| research | pass | 44.8 | 184733 → 178980 |
| hybrid | pass | 88.4 | 287575 → 355388 |

## Vấn đề và xử lý

- Full.6 đọc sai 8 mô tả YAML. Full.7 dùng bộ phân tích YAML ở bước build, chuẩn hóa khoảng trắng và kiểm tra lại từng mô tả. Người cài plugin chỉ cần Python chuẩn cho helper.
- Sửa allowlist portable thiếu tài liệu mà báo cáo nghiệm thu tham chiếu. Sửa hướng dẫn cài đặt trỏ về phiên bản cũ.
- Đường chọn mặc định bỏ bước xếp hạng toàn bộ danh mục khi truy vấn rỗng. Số token trực tiếp vẫn phụ thuộc cách model thực hiện từng lượt.
- Rà liên kết Markdown tương đối ở 10 cây nguồn ghi nhận 26 đường dẫn trên 12 skill không phân giải theo thư mục gốc của skill. Có 19 tham chiếu tài liệu bổ sung không có ở vị trí ghim, 4 đường dẫn tài liệu dịch vụ, 2 ví dụ và 1 dự án ngoài. Tra nguồn sơ cấp cho phần còn thiếu trước khi dùng; chỉ thay thế tài liệu khi đã xác minh nội dung tương ứng. Giữ byte nguồn và checksum để truy vết.

## Giới hạn xác nhận

Ba ca chạy thật xác minh sửa lỗi, brief có nguồn và quyết định thiết kế dẫn đến mã có test. Chúng không đo độ chính xác câu trả lời của từng chuyên gia trên dữ liệu thật. Các workflow cần connector, tài khoản, GPU, dữ liệu riêng hoặc đánh giá chuyên ngành vẫn cần nghiệm thu riêng trước triển khai diện rộng. Không có cơ sở xác nhận mọi câu trả lời đều đúng hoặc hệ thống hết lỗi.

[Bảng từng skill](full7-skill-audit.csv) · [Danh sách đường dẫn cần lưu ý](full-reference-findings.json) · [Lịch sử phiên bản](../CHANGELOG.md)
