# Codex Engineering Research

Bản cài đã nghiệm thu là **1.1.0-full.8**, gồm Ponytail và 19 ghi chú tham chiếu. Báo cáo tích hợp và giới hạn kiểm thử nằm trong `docs/full8-integration.md`.

Repo tổng hợp **skill từ 11 nguồn** thành một plugin Codex cục bộ. Trong bản Full có điều phối, người dùng mô tả đầu ra bằng ngôn ngữ tự nhiên. Codex chọn luồng Engineering, Research hoặc Research-to-Engineering, tra chuyên môn theo giai đoạn và đọc skill gốc sau khi kiểm tra checksum. Mỗi lượt tra trả về tối đa ba ứng viên. Các skill gốc vẫn có tên riêng trong picker.

| Thư mục hoặc tệp | Vai trò |
|---|---|
| `full/skills/engineering-research/` | Điểm vào tự động, metadata Codex và bộ tra cứu offline |
| `full/eligibility.json`, `full/technologies.json` | Phương pháp theo giai đoạn và chuyên môn theo công nghệ |
| `full/ponytail.lock.json`, `full/reference-supplements.json` | Nguồn, checksum Ponytail và ghi chú đối chiếu cho tham chiếu thiếu |
| `full/extended-routes.json` | Quyết định cho từng skill trong 574 mục được rà bổ sung từ Full.4 |
| `docs/full6-route-review.md` | Rà lại 240 skill của Full.5, kèm chuyên môn, quyền và lý do giữ gọi trực tiếp |
| `upstream.lock.json`, `scripts/build_full_plugin.py` | Khóa các revision và đóng gói bản Full |
| `tests/check_full_plugin.py`, `tests/run_full_live.py` | Kiểm tra bản cài và chạy ba ca với Codex thật |
| `skills/`, `src/cer/`, `contracts/`, `workflows/` | Implementation của bản portable |
| `docs/`, `examples/`, `dist/` | Tài liệu, ví dụ và artifact cục bộ |

```text
python -m pip install -r full/requirements-build.txt
python scripts/build_full_plugin.py
```

Mở tệp `*.skill-catalog.html` trong `dist/` để tìm cách gọi theo việc cần làm. Xem [hướng dẫn build và cài bản Full](docs/full-plugin.md). Gói Full dành cho sử dụng cục bộ theo giấy phép của từng nguồn.

## Bản portable

Một plugin Codex cho kỹ thuật phần mềm, nghiên cứu và thí nghiệm. Bạn cài một plugin, thao tác từ workspace của dự án và diễn đạt nhiệm vụ bằng ngôn ngữ tự nhiên. Mỗi tác vụ dài có một bộ trạng thái và chuỗi bằng chứng riêng.

| Chế độ | Dùng khi |
| --- | --- |
| **Engineering** | Làm rõ yêu cầu, triển khai, sửa lỗi và review phần mềm. |
| **Research** | Tìm thông tin gần đây, khảo sát tài liệu, xem lại trích dẫn hoặc làm thí nghiệm. |
| **Research-to-Engineering** | Dùng bằng chứng để chọn thiết kế, viết tiêu chí chấp nhận rồi kiểm tra triển khai. |

Tác vụ nhỏ dùng đường ngắn và một kiểm tra liên quan. Tác vụ nhiều bước dùng các stage và lưu dưới `.cer/tasks/<task_id>/` của workspace. Git cần cho graph Python hoặc kiểm tra upstream. Python 3.10 trở lên chạy toàn bộ helper bằng thư viện chuẩn. uv dùng cho phát triển. Tìm nguồn trực tiếp qua GitHub, Hacker News, Crossref và arXiv cần kết nối mạng. Các truy vấn tích hợp dùng endpoint công khai.

Bản 1.1.0 bổ sung workflow chuyên sâu cho thay đổi API, UI và khả năng tiếp cận, kiểm tra trình duyệt, bảo mật phòng thủ, hiệu năng, vận hành và ghi quyết định. Research bổ sung sàng lọc nghiên cứu qua hai vòng, còn phần thí nghiệm hỗ trợ so sánh hai bộ kết quả trên cùng tập mẫu.

### Cài bản portable từ ZIP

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

Để chạy trực tiếp trên dữ liệu của bạn, xem [sàng lọc bài nghiên cứu](workflows/research/screening.md) và [đánh giá theo cặp](workflows/experiments/paired-evaluation.md).

## Cập nhật và rollback

Giữ bản giải nén trước và bản mới trong hai thư mục. Chạy lệnh `codex plugin remove codex-engineering-research@codex-engineering-research-local` rồi `codex plugin marketplace remove codex-engineering-research-local` trong home đang dùng. Đăng ký thư mục mới và cài lại bằng hai lệnh ở trên. Mở phiên mới, kiểm tra version và resume cùng task ID. Để rollback, dùng thao tác tương tự với thư mục cũ. Nếu schema thay đổi, dùng lộ trình backup trong [hướng dẫn bảo trì](docs/maintenance.md). State thuộc workspace tác vụ.

[Kiến trúc](docs/architecture.md) · [Coverage](docs/capability-coverage.md) · [Nguồn và giấy phép](docs/source-audit.md) · [Nghiệm thu](docs/acceptance.md)
