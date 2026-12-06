# Awesome Skills Pro

[Tiếng Việt](README.vi.md) · [English](README.md)

![Awesome Skills Pro — Engineering và Research cho Codex, kết nối các phương pháp chuyên môn trong một plugin](docs/images/engineering-research-hero.png)

**Một plugin Codex để phát triển phần mềm và nghiên cứu kỹ thuật, từ yêu cầu đến kết quả có kiểm chứng.**

Awesome Skills Pro tập hợp các phương pháp từ **11 nguồn Engineering và Research** vào sản phẩm **Codex Engineering Research**. Bạn mô tả công việc; Codex chọn chuyên môn phù hợp cho từng bước, đọc tài nguyên cần thiết, thực hiện và kiểm tra đầu ra.

[Tính năng](#features) · [Dùng thử](#usage) · [Cài đặt](#installation) · [Cách hoạt động](#how-it-works) · [Nguồn](#sources) · [Đóng góp](#contributing)

<a id="features"></a>
## Từ sửa lỗi đến quyết định thiết kế

- **Engineering có kiểm chứng.** Làm rõ yêu cầu, tìm nguyên nhân lỗi, triển khai thay đổi, chạy test và review theo tác động.
- **Research có nguồn đối chiếu.** Khảo sát tài liệu, đánh giá bằng chứng, phân biệt kết luận với giả thuyết và ghi giới hạn.
- **Kết nối nghiên cứu với triển khai.** Giữ bằng chứng qua quyết định thiết kế, tiêu chí chấp nhận và kiểm thử.
- **Chọn phương pháp theo công việc.** Dùng chuyên môn phù hợp ở bước hiện tại. Việc nhỏ đi theo đường ngắn; việc nhiều bước giữ một kế hoạch chung.
- **Ưu tiên tái sử dụng.** Các phương pháp Ponytail giúp tìm phần đã có, chọn thay đổi vừa đủ và nhận diện nợ kỹ thuật.

<a id="usage"></a>
## Bạn mô tả yêu cầu. Codex phối hợp các bước.

Sau khi cài, mở một chat Codex mới trong dự án và gửi yêu cầu bình thường.

### Sửa lỗi trong dự án

> Sửa hàm tính trung bình để trả về None khi danh sách rỗng. Thêm và chạy test hồi quy, rồi báo kết quả thực tế.

**Đầu ra cần nhận:** bản sửa, test tái hiện và kết quả chạy. Codex chọn phương pháp chẩn đoán hoặc triển khai phù hợp với lỗi.

### Tìm hiểu một vấn đề kỹ thuật

> Viết brief về tính ổn định của phép sắp xếp trong Python. Dùng tài liệu gốc, dẫn URL, ghi ngày truy cập và giới hạn của kết luận.

**Đầu ra cần nhận:** bản tổng hợp ngắn, nguồn cho các kết luận và phạm vi áp dụng. Bạn có thể cung cấp tài liệu hoặc yêu cầu tìm nguồn theo chủ đề, phiên bản và khoảng thời gian.

### Dùng bằng chứng để chọn và xây giải pháp

> Đọc tài liệu Python để thiết kế parser chỉ nhận YYYY-MM-DD. Ghi nguồn và quyết định, triển khai parser, rồi test ngày nhuận, ngày sai và dạng viết liền.

**Đầu ra cần nhận:** nguồn → quyết định → tiêu chí chấp nhận → mã → test.

Cũng có thể yêu cầu review một diff, đọc kiến trúc codebase hoặc “Rà shortcut trong mã và viết sổ nợ kỹ thuật”. Nếu muốn xem chuyên môn cụ thể, mở catalog HTML offline đi kèm gói.

<a id="installation"></a>
## Bắt đầu với Codex

**Yêu cầu:** Python 3.10+, Git, uv và Codex CLI có lệnh `codex plugin`. Phiên bản CLI đã nghiệm thu cho Full.8 là `0.171.0-alpha.13.2`. Các lượt làm việc với mô hình cần đăng nhập Codex; tác vụ dùng dịch vụ ngoài cần tài khoản và tài nguyên tương ứng.

### Build và cài bản Full

Chạy từ terminal:

```sh
git clone https://github.com/hoangvu14092005/awesome-skills-pro.git
cd awesome-skills-pro

uv run --with-requirements full/requirements-build.txt python scripts/build_full_plugin.py

python -B tests/check_full_plugin.py dist/codex-engineering-research-1.1.0-full.8.zip --keep-base dist/full8-check

codex plugin marketplace add ./dist/full8-check/pkg --json
codex plugin add codex-engineering-research@codex-engineering-research-full --json
```

Bước kiểm tra đối chiếu checksum và cài thử gói trong Codex home riêng. Sau đó hai lệnh cuối đăng ký bản giải nén cho Codex của bạn. Giữ thư mục `dist/full8-check/pkg` sau khi cài. Nếu thư mục kiểm tra đã tồn tại, chọn một tên mới và sửa đường dẫn ở lệnh đăng ký.

Mở **chat mới trong workspace dự án** và thử một yêu cầu ở trên. Gói đã giải nén có `skill-catalog.html` để tra cứu.

Builder tải các revision đã ghim và tạo ZIP, checksum, báo cáo nguồn cùng catalog trong `dist/`. Bản Full được build cục bộ theo giấy phép của các thành phần. Xem [hướng dẫn Full](docs/full-plugin.md) để cài từ ZIP đã có và [cài đặt cô lập](docs/installation.md) để thử với cấu hình riêng.

### Cập nhật và quay lại bản trước

Giữ thư mục bản cũ, build và kiểm tra bản mới, rồi đăng ký lại marketplace với thư mục đích. Mở chat mới và kiểm tra version sau khi đổi. Cách thay bản, phục hồi và kiểm tra dữ liệu tác vụ được ghi trong [hướng dẫn bảo trì](docs/maintenance.md).

<a id="how-it-works"></a>
## Cách các chuyên môn làm việc cùng nhau

![Kiến trúc từ yêu cầu qua Codex, bộ chọn chuyên môn và nguồn đã ghim đến kết quả trong workspace](docs/images/architecture.png)

Skill `engineering-research` là điểm vào tự động. Codex xác định mục tiêu và bước hiện tại, helper tra danh mục offline theo giai đoạn, chuyên môn và quyền của nhiệm vụ. Mỗi lần tra trả tối đa ba ứng viên; phương pháp được đọc sau khi kiểm tra checksum.

Các bước chạy bằng công cụ và quyền của phiên Codex. Code, test, tài liệu và kết quả thuộc workspace dự án. Những thay đổi tác động ra dịch vụ ngoài phải phù hợp phạm vi đã được cho phép.

| Engineering | Research | Research → Engineering |
|---|---|---|
| Hiểu yêu cầu → thiết kế vừa đủ → triển khai → test/review | Câu hỏi → tìm nguồn → đánh giá → tổng hợp và kiểm tra trích dẫn | Bằng chứng → quyết định → tiêu chí chấp nhận → triển khai → đánh giá |

## Trạng thái và phạm vi đã kiểm tra

Bản Full hiện tại là **1.1.0-full.8**, gồm **1.053 skill chuyên môn**. Trong đó **914 skill đủ điều kiện tự chọn**; các skill còn lại có thể được gọi trực tiếp. Một skill điều phối được kích hoạt ngầm. Có mặt trong gói, đủ điều kiện tự chọn và đã chạy thành công là những mốc cần kiểm tra riêng.

Ba luồng minh họa ở trên cùng một ca Ponytail lập sổ nợ đã chạy thật trong Codex. Báo cáo cũng ghi phạm vi chưa nghiệm thu và kết quả đo token; mức tiết kiệm chi phí hoặc độ trễ tổng thể chưa được chứng minh. [Báo cáo Full.8](docs/full8-integration.md) · [Các đợt nghiệm thu tiếp theo](docs/acceptance.md)

<a id="sources"></a>
## Kế thừa phương pháp từ 11 nguồn

| Nguồn | Chuyên môn được đưa vào bộ này |
|---|---|
| [OpenAI Plugins](https://github.com/openai/plugins) | Chuẩn đóng gói, discovery và các chuyên môn theo dịch vụ. |
| [Matt Pocock](https://github.com/mattpocock/skills) | Requirements, domain, thiết kế và nghiên cứu kỹ thuật. |
| [Superpowers](https://github.com/obra/superpowers) | Planning, debugging, TDD và verification. |
| [Addy Osmani](https://github.com/addyosmani/agent-skills) | Review và chất lượng production. |
| [Last30Days](https://github.com/mvanhorn/last30days-skill) | Discovery thông tin mới và tín hiệu cộng đồng. |
| [Academic Research Skills](https://github.com/Imbad0202/academic-research-skills-codex) | Literature review và trích dẫn học thuật. |
| [AI Research Skills](https://github.com/Orchestra-Research/AI-Research-SKILLs) | AI/ML, thí nghiệm, đánh giá và tái lập. |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Cấu trúc codebase và phân tích phụ thuộc. |
| [Planning with Files](https://github.com/OthmanAdi/planning-with-files) | Kế hoạch và tiến độ bền vững trong file. |
| [ECC](https://github.com/affaan-m/ECC) | Phương pháp chuyên ngành, context và đánh giá. |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | Thay đổi vừa đủ, review, audit và sổ nợ kỹ thuật. |

Mười nguồn đầu được khóa trong `upstream.lock.json`; Ponytail trong `full/ponytail.lock.json`. Artifact ghi revision, checksum và giấy phép của thành phần nhập. Maintainer rà nội dung, quyền phân phối và khả năng tương thích trước khi cập nhật nguồn. [Nguồn và attribution](THIRD_PARTY_NOTICES.md)

<a id="contributing"></a>
## Dành cho người đóng góp

Bắt đầu từ `full/skills/engineering-research/` nếu sửa điều phối, `full/*.json` nếu sửa quy tắc chọn, hoặc `scripts/build_full_plugin.py` nếu sửa đóng gói. Bộ kiểm tra nằm trong `tests/`.

Một đóng góp nên mô tả được vấn đề, thay đổi hành vi và bằng chứng kiểm chứng. Với skill mới hoặc nội dung upstream, kèm nguồn, revision, giấy phép và điều kiện dùng. Hướng dẫn phát triển nằm trong `AGENTS.md`.

Chạy trước khi build:

```sh
uv lock --check
python scripts/cer.py validate
python -B -m unittest discover -s tests -v
```

Thay đổi routing và runtime cần kiểm tra trên artifact đã giải nén. Thay bản cài đang dùng cần ba luồng Codex tự chọn đạt trên đúng ứng viên. Cách nghiệm thu, ghi lịch sử và cập nhật hình ảnh nằm trong [maintenance](docs/maintenance.md) và [bảo trì README](docs/readme-maintenance.md).

<details>
<summary>Bản portable và cấu trúc phát triển</summary>

Ngoài Full, repo giữ bản portable `1.1.0` với workflow, state có schema và helper nguyên bản của CER. Build bằng `python scripts/cer.py build`, dùng marketplace `codex-engineering-research-local`. Chi tiết ở [kiến trúc portable](docs/architecture.md) và [hướng dẫn sử dụng](docs/usage.md).

```text
full/          Điểm vào Full, bộ chọn và metadata nguồn
scripts/       Build, so usage và CLI nội bộ
tests/         Kiểm tra logic, artifact và luồng sử dụng
src/cer/       Helper của bản portable
workflows/     Workflow và reference của portable
docs/          Tài liệu, hình ảnh và báo cáo nghiệm thu
examples/      Ví dụ theo mode
```

</details>

## Giấy phép

Mã nguyên bản của CER dùng [MIT](LICENSE). Các thành phần trong Full giữ giấy phép riêng, bao gồm giới hạn phi thương mại của Academic Research Suite. Đọc [third-party notices](THIRD_PARTY_NOTICES.md) trước khi sử dụng hoặc phân phối lại.

[Lịch sử thay đổi](CHANGELOG.md) · [Hướng dẫn Full](docs/full-plugin.md) · [Nghiệm thu](docs/acceptance.md) · [Bảo trì](docs/maintenance.md)

[Kiểm tra hồ sơ thử nghiệm native/custom ngoại tuyến](docs/trial-audit.md).
