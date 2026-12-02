# Codex Engineering Research

**Mô tả việc cần làm. Codex chọn phương pháp, thực hiện và kiểm chứng kết quả.**

Một plugin dành cho kỹ thuật phần mềm và nghiên cứu kỹ thuật, tập hợp phương pháp từ **11 nguồn**. Bạn có thể sửa lỗi có test, tổng hợp tài liệu có trích dẫn, hoặc dùng bằng chứng để quyết định thiết kế rồi triển khai.

Bản Full đã nghiệm thu là **1.1.0-full.8**. Có **1.053 skill chuyên môn**, trong đó **914 skill đủ điều kiện tự chọn**, và **một skill điều phối được kích hoạt ngầm**. Điều kiện gồm giai đoạn công việc, chuyên môn và quyền cho thao tác tương ứng. Số liệu và giới hạn kiểm thử được ghi trong [báo cáo Full.8](docs/full8-integration.md).

[Giới thiệu](#overview) · [Cài đặt](#install) · [Sử dụng](#usage) · [Kiến trúc](#architecture) · [Quy trình](#workflow) · [Nguồn](#sources) · [Đóng góp](#contributing)

<a id="overview"></a>
## Bạn có thể làm gì?

| Nhu cầu | Cách plugin hỗ trợ |
|---|---|
| Sửa lỗi và phát triển tính năng | Làm rõ hợp đồng đầu vào/đầu ra, tìm nguyên nhân, triển khai và kiểm thử phù hợp. |
| Nghiên cứu kỹ thuật | Tìm hoặc đọc nguồn sơ cấp, đánh giá bằng chứng, viết kết luận có trích dẫn và giới hạn. |
| Nghiên cứu để chọn thiết kế | Giữ chuỗi nguồn → quyết định → tiêu chí chấp nhận → mã → test. |
| Đọc và review dự án | Chọn phương pháp đọc code, truy vấn cấu trúc, review diff hoặc audit theo phạm vi. |
| Giảm phần việc thừa | Phương pháp Ponytail ưu tiên khả năng dùng lại, thay đổi vừa đủ và sổ nợ từ chú thích trong code. |
| Tra cứu chuyên môn | Catalog offline giúp tìm skill theo việc cần làm, nhóm và nguồn. |

![Catalog offline của bản Full.8 với ô tìm kiếm, bộ lọc và danh sách skill](docs/images/catalog-full8.png)

*Ảnh chụp catalog thật trong Chrome. Catalog dùng để tra cứu khi muốn xem hoặc gọi một phương pháp cụ thể; các ví dụ bên dưới sử dụng yêu cầu tự nhiên trong Codex.*

<a id="install"></a>
## Cài đặt bản Full

### Chuẩn bị

- **Codex CLI** đã đăng nhập để chạy các lượt với mô hình. Phiên bản đã nghiệm thu là `0.171.0-alpha.13.2`; kiểm tra bằng `codex --version` và `codex plugin --help`.
- **Python 3.10+**, **Git** và **uv** để build từ mã nguồn. Helper trong bản cài dùng thư viện chuẩn Python; bước build sử dụng PyYAML được ghim trong `full/requirements-build.txt`.
- Kết nối mạng cho lần tải nguồn đầu tiên. Một số phương pháp cần dịch vụ, tài khoản, dataset hoặc GPU tương ứng với công việc.

### Build, kiểm tra và cài một plugin

Chạy từ terminal. Bộ kiểm tra giải nén vào thư mục mới và cài thử bằng một Codex home riêng, sau đó bạn đăng ký chính thư mục `pkg` cho Codex đang dùng.

```sh
git clone https://github.com/hoangvu14092005/awesome-skills-pro.git
cd awesome-skills-pro

uv run --with-requirements full/requirements-build.txt python scripts/build_full_plugin.py

python -B tests/check_full_plugin.py dist/codex-engineering-research-1.1.0-full.8.zip --keep-base dist/full8-check

codex plugin marketplace add ./dist/full8-check/pkg --json
codex plugin add codex-engineering-research@codex-engineering-research-full --json
```

Giữ thư mục `dist/full8-check/pkg` sau khi cài vì nó là nguồn marketplace. Nếu `dist/full8-check` đã tồn tại, chọn một thư mục mới cho bước kiểm tra và dùng đường dẫn `pkg` tương ứng ở lệnh tiếp theo.

Builder tạo ZIP, checksum SHA-256, báo cáo provenance và catalog HTML trong `dist/`. Bộ kiểm tra đối chiếu checksum, nội dung skill, tham chiếu và discovery của Codex. Khi nhận ZIP từ người khác, đối chiếu checksum qua kênh bạn tin cậy trước khi dùng.

Mở **chat Codex mới trong workspace dự án** để nạp skill. Bạn có thể mở `dist/codex-engineering-research-1.1.0-full.8.skill-catalog.html` bằng trình duyệt để xem danh mục.

Xem [hướng dẫn Full](docs/full-plugin.md) và [cài thử cô lập](docs/installation.md) nếu muốn dùng ZIP đã có hoặc một Codex home riêng. Giấy phép từng nguồn được giải thích ở [phần giấy phép](#license).

<a id="usage"></a>
## Sử dụng bằng yêu cầu tự nhiên

### Engineering — sửa hoặc xây phần mềm

> Sửa hàm tính trung bình để trả về None khi danh sách rỗng. Thêm và chạy test hồi quy, rồi báo kết quả thực tế.

Codex chọn phương pháp sửa lỗi hoặc triển khai phù hợp. Tác vụ nhỏ đi qua hiểu yêu cầu → thực hiện → kiểm tra liên quan.

### Research — trả lời bằng bằng chứng

> Viết brief về tính ổn định của phép sắp xếp trong Python. Dùng tài liệu gốc, dẫn URL, ghi ngày truy cập và giới hạn của kết luận.

Codex chọn phương pháp nghiên cứu, đọc phần nguồn cần thiết và ghi kết luận có thể đối chiếu.

### Research → Engineering — biến bằng chứng thành mã

> Đọc tài liệu Python để thiết kế parser chỉ nhận YYYY-MM-DD. Ghi nguồn và quyết định, triển khai parser, rồi test ngày nhuận, ngày sai và dạng viết liền.

Codex giữ bằng chứng qua bước chọn thiết kế và tiêu chí chấp nhận, rồi dùng phương pháp triển khai và kiểm thử.

Bạn cũng có thể yêu cầu “Rà các shortcut trong mã và viết sổ nợ kỹ thuật” để dùng phương pháp Ponytail. Với tác vụ cần dịch vụ ngoài, nêu rõ tài nguyên, phạm vi, người nhận và ngân sách nếu có. Quyền truy cập và quyền thực hiện được kiểm tra theo nhiệm vụ.

<a id="architecture"></a>
## Kiến trúc và cách chọn skill

![Luồng từ yêu cầu tự nhiên qua Codex, bộ chọn skill và tài nguyên đã ghim đến kết quả trong workspace](docs/images/architecture.svg)

Codex đọc điểm vào `engineering-research`, xác định mode và giai đoạn rồi gọi helper tra cứu offline. Helper lọc chuyên môn, điều kiện quyền và trả tối đa ba ứng viên. Lệnh `--apply` chọn một phương pháp và trả hướng dẫn sau khi xác minh checksum. Các phương pháp thông dụng có tóm tắt ngắn; bản gốc đầy đủ vẫn có thể được đọc khi cần.

Các thao tác dùng công cụ và quyền của phiên Codex. Code, test và báo cáo được tạo trong workspace dự án. Chi tiết các file nội bộ và cách bảo trì nằm trong [hướng dẫn Full](docs/full-plugin.md) và [bảo trì](docs/maintenance.md).

```mermaid
flowchart LR
    E["Yêu cầu phần mềm"] --> I["Triển khai"] --> V["Test và review"]
    R["Câu hỏi nghiên cứu"] --> S["Đánh giá nguồn"] --> B["Kết luận có trích dẫn"]
    S --> D["Quyết định + tiêu chí chấp nhận"] --> I
    V --> H["Bàn giao kết quả và giới hạn"]
    B --> H
```

<a id="workflow"></a>
## Làm việc cùng AI theo bằng chứng

1. **Chốt kết quả mong muốn.** Nêu hành vi cần đạt, phạm vi và cách kiểm tra. Với việc nhiều bước, duy trì một kế hoạch chung.
2. **Đọc trước khi thay đổi.** Kiểm tra caller, quy ước dự án, phần có thể dùng lại và rủi ro của dữ liệu bị tác động.
3. **Nghiên cứu vừa đủ để quyết định.** Ưu tiên tài liệu phiên bản đang dùng, mã nguồn hoặc paper gốc. Dùng tín hiệu cộng đồng để tìm hướng và ghi rõ độ bao phủ tìm kiếm.
4. **Triển khai và kiểm chứng.** Tái hiện lỗi khi cần, chạy test phù hợp và lưu kết quả thực tế. Giữ claim, quyết định và acceptance criteria xuyên suốt tác vụ.
5. **Bàn giao có giới hạn rõ.** Ghi phần đã kiểm tra, rủi ro còn lại và điều kiện tiếp tục. Đo usage và thời gian từ sự kiện chạy khi có dữ liệu.

### Nghiên cứu và cập nhật nguồn

Tách ngày công bố, ngày truy cập và cửa sổ tìm kiếm. Phân biệt dữ kiện, suy luận và giả thuyết. Với thí nghiệm, ghi phiên bản code/model/dataset, cấu hình, seed, baseline, metric và điều kiện dừng.

Khi cập nhật nguồn, maintainer đọc thay đổi và giấy phép, chọn revision, cập nhật lock và mapping, rồi build và thử trong môi trường cô lập. Việc cập nhật instruction upstream thuộc quy trình bảo trì có kiểm soát. Xem [audit nguồn](docs/source-audit.md), [coverage](docs/capability-coverage.md) và [maintenance](docs/maintenance.md).

## Chất lượng đã kiểm chứng

Ở mốc Full.8, bộ kiểm tra mã nguồn có **35 bài đạt**. Artifact được cài riêng trong Codex và đã chạy thật **ba luồng chính cùng một ca Ponytail lập sổ nợ**. Catalog cũng được kiểm tra trên Chrome. Các số này mô tả phạm vi nghiệm thu; mỗi chuyên gia, dịch vụ và dataset vẫn cần kiểm tra theo trường hợp sử dụng.

Trong cặp đối chứng mới với Full.7, tổng input giảm **0,9%**, còn input chưa cache tăng **8,2%** và thời gian tăng **7,6%**. Chưa có bằng chứng về tiết kiệm chi phí hoặc độ trễ tổng thể. Xem [phương pháp đo và kết quả đầy đủ](docs/full8-integration.md).

<a id="sources"></a>
## Các nguồn được tổng hợp

| Nguồn | Vai trò trong bộ phương pháp |
|---|---|
| [OpenAI Plugins](https://github.com/openai/plugins) | Đóng gói, discovery và các chuyên môn theo công cụ/dịch vụ. |
| [Matt Pocock](https://github.com/mattpocock/skills) | Requirements, domain, thiết kế và nghiên cứu kỹ thuật. |
| [Superpowers](https://github.com/obra/superpowers) | Planning, debugging, TDD và verification. |
| [Addy Osmani](https://github.com/addyosmani/agent-skills) | Review và chất lượng production theo phạm vi thay đổi. |
| [Last30Days](https://github.com/mvanhorn/last30days-skill) | Discovery thông tin mới và tín hiệu cộng đồng. |
| [Academic Research Skills](https://github.com/Imbad0202/academic-research-skills-codex) | Literature review, phương pháp và trích dẫn học thuật. |
| [AI Research Skills](https://github.com/Orchestra-Research/AI-Research-SKILLs) | AI/ML, huấn luyện, inference, đánh giá và tái lập. |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Cấu trúc codebase, đồ thị phụ thuộc và impact analysis. |
| [Planning with Files](https://github.com/OthmanAdi/planning-with-files) | Kế hoạch và tiến độ bền vững trong file. |
| [ECC](https://github.com/affaan-m/ECC) | Phương pháp chuyên ngành, context và đánh giá. |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | Thay đổi vừa đủ, review, audit và sổ nợ kỹ thuật. |

Revision của mười nguồn đầu nằm trong `upstream.lock.json`; Ponytail nằm trong `full/ponytail.lock.json`. Bản Full chọn thành phần có consumer và ghi provenance, checksum, giấy phép trong artifact. Phạm vi nhập Ponytail và 19 ghi chú CER được mô tả ở [báo cáo tích hợp](docs/full8-integration.md).

<a id="contributing"></a>
## Phát triển và đóng góp

### Định vị mã nguồn

| Đường dẫn | Vai trò |
|---|---|
| `full/skills/engineering-research/` | Điểm vào và bộ chọn của Full. |
| `full/*.json` | Quy tắc lựa chọn, điều kiện, nguồn Ponytail và ghi chú tham chiếu. |
| `scripts/build_full_plugin.py` | Đóng gói Full và provenance từ các revision đã khóa. |
| `tests/` | Unit test, kiểm tra artifact, catalog và các ca model thật. |
| `skills/`, `src/cer/`, `contracts/`, `workflows/` | Implementation và contract của bản portable. |
| `docs/`, `examples/` | Tài liệu, hình minh họa, ví dụ và báo cáo nghiệm thu. |

Mở issue với mục tiêu, bước tái hiện, phiên bản và kết quả mong muốn. Với pull request, mô tả thay đổi quan sát được, nguồn/giấy phép nếu có, lệnh kiểm tra và giới hạn. Tôn trọng dữ liệu riêng của dự án.

Chạy các kiểm tra bắt buộc trước khi build:

```sh
uv lock --check
python scripts/cer.py validate
python -B -m unittest discover -s tests -v
```

Khi sửa routing, runtime path hoặc dependency, kiểm tra lại artifact đã giải nén và các ca bị tác động. Chỉ đổi bản cài đang dùng sau khi ba luồng Codex tự chọn đạt trên đúng ứng viên. Quy ước ở `AGENTS.md`; cách tái tạo hình README nằm trong [hướng dẫn tài liệu](docs/readme-maintenance.md).

## Cập nhật và rollback

Giữ hai thư mục giải nén theo phiên bản. Khi nâng cấp, gỡ plugin và marketplace Full đang đăng ký, thêm thư mục phiên bản đích rồi cài lại:

```sh
codex plugin remove codex-engineering-research@codex-engineering-research-full
codex plugin marketplace remove codex-engineering-research-full
codex plugin marketplace add <extracted-root> --json
codex plugin add codex-engineering-research@codex-engineering-research-full --json
```

Để rollback, dùng thư mục của bản trước trong cùng chuỗi lệnh. Mở chat mới sau khi đổi. Chi tiết kiểm tra state và phục hồi ở [maintenance](docs/maintenance.md).

## Bản portable

Bản portable `1.1.0` cung cấp workflow và helper nguyên bản của CER, state có schema, research adapters, graph Python và thí nghiệm CPU. Nó được build bằng `python scripts/cer.py build` và dùng marketplace `codex-engineering-research-local`. Xem [kiến trúc portable](docs/architecture.md), [luồng sử dụng](docs/usage.md) và [các ví dụ](examples/engineering.md) để chọn đúng gói cho nhu cầu.

<a id="license"></a>
## Giấy phép và tài liệu tham khảo

Phần mã nguyên bản của CER dùng [MIT](LICENSE). Bản Full chịu điều kiện của từng thành phần, bao gồm giới hạn phi thương mại của Academic Research Suite; dùng gói cục bộ theo các điều kiện đó. Đọc [third-party notices](THIRD_PARTY_NOTICES.md) trước khi phân phối lại.

Tài liệu nền tảng được đối chiếu ngày **02-12-2026**. Chuẩn Codex có thể phát triển theo phiên bản; lệnh cài ở trên bám phiên bản đã nghiệm thu của dự án. [OpenAI — Build skills](https://learn.chatgpt.com/docs/build-skills) · [OpenAI — Plugins](https://learn.chatgpt.com/docs/plugins)

[Lịch sử thay đổi](CHANGELOG.md) · [Hướng dẫn Full](docs/full-plugin.md) · [Nghiệm thu](docs/acceptance.md) · [Báo cáo Full.8](docs/full8-integration.md)
