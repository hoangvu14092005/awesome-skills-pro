# Báo cáo nghiệm thu Codex Engineering Research 1.0.0

Ngày kiểm tra 02-12-2026. Repo làm việc là `awesome-skills-pro`. Tên sản phẩm và plugin là `codex-engineering-research`, marketplace cục bộ là `codex-engineering-research-local`. Bản phát hành được xây cục bộ. CI GitHub đã có workflow trong repo và chưa chạy trên GitHub.

## Gói phát hành và kiến trúc

- `dist/codex-engineering-research-1.0.0.zip` có 65 tệp được chọn theo allowlist, với manifest tại root và đúng một marketplace entry.
- SHA-256 là `d5387ca238cba0844652faeea5d08fe09a54e85b4900dea64f2ce05df4a46804`. Build hai lần cho ra cùng checksum. Có tệp checksum và provenance riêng.
- `plugin.json` là nguồn version. Manifest được kiểm tra với bản schema Agent Plugins 1.0.0 chính thức có SHA-256 `0a4aad95ce337878ad38802ebf0daa3fde76abe3f65400c86bcbb1ec0b3ab883`. Codex đọc trực tiếp manifest portable.
- Public skill duy nhất là `codex-engineering-research:cer-workflow`. Registry quyết định capability theo stage và chỉ mở tài liệu liên quan. Codex thực hiện công cụ. Helper Python kiểm tra state, exit artifacts, handoff và dữ liệu hỗ trợ.
- Mỗi task dài dùng ba tệp Markdown dưới workspace đích. Plan dùng schema v2 và khóa cập nhật, có kiểm tra thế hệ, session, revision Git và SHA-256 của artifact. Claim IDs, requirement IDs và chứng cứ test theo cùng chuỗi bàn giao.
- Runtime helper dùng Python standard library, kiểm tra bằng Python 3.10.11 trên Windows và 3.10.12 trên Ubuntu 22.04 WSL. Source suite cũng chạy với Python 3.13.2. Git hỗ trợ graph và upstream audit. Phiên bản Codex CLI thấp nhất đã chạy là `0.171.0-alpha.13.2`.
- Mã sản phẩm dùng MIT. Mười upstream là reference, ghim 91 Git blob và kiểm lại byte, không có file upstream nhập vào artifact. [Coverage](capability-coverage.md) · [Kiểm toán nguồn](source-audit.md) · [Giấy phép và attribution](../THIRD_PARTY_NOTICES.md)

## Kết quả theo yêu cầu nghiệm thu

| # | Cổng | Trạng thái và bằng chứng |
| --- | --- | --- |
| 1 | Manifest, marketplace và identity | **Pass.** Kiểm tra schema chính thức và registry. Cài ZIP thật qua một marketplace cục bộ. |
| 2 | Discovery | **Pass.** App Server trên Ubuntu WSL chỉ thấy một skill CER. Checkout tác giả được che bằng private mount và không có user upstream skills. Windows cũng cài và thấy đúng một skill trong plugin. User-level skills của Windows vẫn có thể xuất hiện trong danh sách chung của Codex. |
| 3 | Routing bằng ngôn ngữ tự nhiên | **Blocked** ở model turn. `codex debug prompt-input` cho thấy mô hình sẽ nhận metadata skill cùng cả prompt Engineering và Research tự nhiên. CLI route đã chạy trực tiếp theo registry. Chưa quan sát mô hình tự chọn skill. |
| 4 | Sửa lỗi nhỏ | **Pass** với recipe xác định chạy từ artifact. Ca danh sách rỗng tái hiện `ZeroDivisionError`, sửa rồi chạy kiểm tra rỗng và không rỗng. Không tạo plan trong case này. **Blocked** đối với model thực thi. |
| 5 | Feature nhiều bước | **Pass** với recipe xác định. Một plan, importer chạy thật, đủ nối yêu cầu → triển khai → test → bàn giao → review. **Blocked** đối với model thực thi. |
| 6 | Research brief | **Pass** với recipe xác định và kiểm tra độc lập nguồn sơ cấp thật. Giới hạn kết luận thuộc kiến trúc mà bài báo mô tả. **Blocked** đối với model viết brief. [Bài báo Transformer](https://arxiv.org/abs/1706.03762) |
| 7 | Research-to-Engineering | **Pass** với recipe xác định. Kiểm tra claim ID đi qua quyết định và acceptance criteria, sau đó chạy parser với ngày nhuận, ngày không tồn tại và định dạng compact. **Blocked** đối với model thực thi. [Tài liệu Python](https://docs.python.org/3/library/datetime.html#datetime.date.fromisoformat) |
| 8 | Thí nghiệm AI/ML | **Pass** với helper thật từ ZIP. Seed 42, 64 train và 32 holdout, baseline 19/32 (59,375%), candidate 32/32 (100%). Số liệu chỉ áp dụng cho dữ liệu tổng hợp trong ví dụ. |
| 9 | Resume, song song và hai task | **Pass.** Hai task trong cùng workspace vẫn tách biệt. Test từ chối cập nhật cùng thế hệ và phát hiện drift revision hoặc artifact. Migration v1 → v2 có bản phục hồi và test đọc lại. |
| 10 | Dependency, quyền và hook | **Pass** với doctor, test thiếu binary và xác nhận home thực chưa đăng nhập. GitHub và Crossref trả lead thật. arXiv API trả HTTP 403 nên lane đó **Blocked**. Hook trust **Skipped** vì release không khai báo hook. |
| 11 | Cách ly checkout và cache | **Pass.** Test WSL che checkout, mở từ workspace thứ hai, không cần upstream và không sinh bytecode hoặc thay đổi file cài. |
| 12 | Cài/chạy lặp lại | **Pass.** Cài lại cùng identity giữ đúng một cache plugin. Task trùng ID bị từ chối. Không có registration hook/MCP. |
| 13 | Nâng version và rollback | **Pass.** Cài fixture 1.0.1 cùng schema rồi quay về 1.0.0. Cả hai thao tác kiểm tra state bằng lệnh resume, tiêu chí, stage và checksum artifact. Fixture chỉ dùng để kiểm thử tương thích. |

## Lệnh và hồ sơ chạy

| Hồ sơ trong `dist/acceptance/` | Lệnh hoặc phạm vi |
| --- | --- |
| `source-python310.txt`, `source-python313.txt` | `python -B -m unittest discover -s tests -v`; chạy gate Codex trên Python 3.10, đánh dấu bỏ qua gate đó trên Python 3.13. |
| `wsl-tests.txt`, `cli-linux.json`, `cli-windows.json` | `codex plugin marketplace add`, `codex plugin add`, `codex app-server`, `codex debug prompt-input`, cài lại, nâng version và rollback. |
| `build.json`, `official-schema.json`, `uv.txt` | `cer.py validate --manifest-schema`, `cer.py build`, so sánh hai ZIP, `cer.py verify-archive` và `uv lock --check --offline`. |
| `upstream-audit.json` | `cer.py upstreams check --audit-dir` trên Git object cache riêng của 10 nguồn đã ghim. |
| `cpu-linux.json`, `public-research.json` | `cer.py experiment-smoke --seed 42` từ ZIP và `cer.py discover` với 3 provider công khai. |
| `model.json` | Gate xác nhận home cô lập chưa được xác thực. Không có model turn trả phí hoặc sử dụng thông tin đăng nhập hiện có. |

**Artifact đã build.** Nghiệm thu CLI cài đặt, discovery và trạng thái đã chạy. Nghiệm thu các lượt chạy do mô hình điều phối còn bị chặn vì home thử nghiệm chưa đăng nhập. Lệnh chạy lại các lượt này nằm trong [quy trình nghiệm thu](acceptance.md).
