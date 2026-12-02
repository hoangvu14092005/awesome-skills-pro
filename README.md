# Codex Engineering Research

Một plugin Codex cho kỹ thuật phần mềm, nghiên cứu và thí nghiệm. Bạn cài một plugin, thao tác từ workspace của dự án và diễn đạt nhiệm vụ bằng ngôn ngữ tự nhiên. Mỗi tác vụ dài có một bộ trạng thái và chuỗi bằng chứng riêng.

| Chế độ | Dùng khi |
| --- | --- |
| **Engineering** | Làm rõ yêu cầu, triển khai, sửa lỗi và review phần mềm. |
| **Research** | Tìm thông tin gần đây, khảo sát tài liệu, xem lại trích dẫn hoặc làm thí nghiệm. |
| **Research-to-Engineering** | Dùng bằng chứng để chọn thiết kế, viết tiêu chí chấp nhận rồi kiểm tra triển khai. |

Tác vụ nhỏ dùng đường ngắn và một kiểm tra liên quan. Tác vụ nhiều bước dùng các stage và lưu dưới `.cer/tasks/<task_id>/` của workspace. Git cần cho graph Python hoặc kiểm tra upstream. Python 3.10 trở lên chạy toàn bộ helper, không cài thêm package Python. Git, Codex và uv là công cụ cài riêng. uv dùng cho phát triển. Research trực tiếp qua GitHub, Crossref và arXiv yêu cầu kết nối mạng, không yêu cầu API key. Bạn có thể dùng nguồn/tìm kiếm được Codex cho phép hoặc tài liệu có sẵn.

## Cài từ gói ZIP

Phiên bản thấp nhất đã kiểm tra là Codex CLI `0.171.0-alpha.13.2`. Xem [compatibility](docs/compatibility.md) để biết phần đã chạy. Xác minh SHA-256 trong tệp `.zip.sha256`. Giải nén ZIP vào thư mục riêng và dùng đường dẫn chứa `plugin.json`:

```text
codex plugin marketplace add <extracted-root>
codex plugin add codex-engineering-research@codex-engineering-research-local
codex plugin list --json
python <extracted-root>/scripts/cer.py doctor --check-auth
```

Mở một phiên Codex mới từ workspace tác vụ. Dùng yêu cầu tự nhiên hoặc chọn skill `cer-workflow` trong picker. Để thử cài tách biệt, thiết lập `CODEX_HOME` riêng cho tiến trình thử nghiệm theo [hướng dẫn cài](docs/installation.md). Các turn với mô hình và công cụ tìm kiếm riêng của Codex cần quyền sử dụng trong home đó. `doctor --probe-network` kiểm tra một truy vấn công khai, còn `--check-auth` đọc trạng thái đăng nhập.

## Thử ba chế độ

- **Engineering** — “Sửa lỗi xử lý danh sách rỗng. Chạy lại ca tái hiện và ghi lệnh kiểm tra.”
- **Research** — “Tổng hợp bằng chứng sơ cấp về cách pip giải quyết dependency. Phân biệt sự thật, suy luận và điểm chưa kiểm chứng.”
- **Research-to-Engineering** — “Đọc tài liệu Python về parse ngày ISO. Dùng kết luận để chọn hợp đồng đầu vào cho parser và triển khai kiểm thử chấp nhận.”

Xem [ví dụ đầy đủ](examples/engineering.md), [Research](examples/research.md), [Research-to-Engineering](examples/research-to-engineering.md) và [luồng sử dụng](docs/usage.md). Thử thí nghiệm CPU bằng `python <extracted-root>/scripts/cer.py experiment-smoke --seed 42`.

## Cập nhật và rollback

Giữ bản giải nén trước và bản mới trong hai thư mục. Chạy lệnh `codex plugin remove codex-engineering-research@codex-engineering-research-local` rồi `codex plugin marketplace remove codex-engineering-research-local` trong home đang dùng. Đăng ký thư mục mới và cài lại bằng hai lệnh ở trên. Mở phiên mới, kiểm tra version và resume cùng task ID. Để rollback, dùng thao tác tương tự với thư mục cũ. Nếu schema thay đổi, dùng lộ trình backup trong [hướng dẫn bảo trì](docs/maintenance.md). State thuộc workspace tác vụ.

[Kiến trúc](docs/architecture.md) · [Coverage](docs/capability-coverage.md) · [Nguồn và giấy phép](docs/source-audit.md) · [Nghiệm thu](docs/acceptance.md)
