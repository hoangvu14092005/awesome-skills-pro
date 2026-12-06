# Đánh giá tầng chọn phương pháp và luồng Codex mặc định

Ngày đánh giá: **05/12/2026**, múi giờ Asia/Bangkok. Mã nguồn được kiểm tra: commit `7c329a7` của awesome-skills-pro. Hồ sơ đo và kiểm tra nằm trong [evidence.json](evidence.json), lệnh cùng kết quả đầy đủ nằm trong [checks.log](checks.log).

## 1. Verdict — Kết luận đánh giá

**Chưa có cơ sở để coi tầng chọn phương pháp tùy chỉnh là thành phần bắt buộc hoặc tốt hơn luồng chọn skill của Codex. Không nên bổ sung một tầng chọn thứ ba.** Với use case mới, ưu tiên skill dùng cơ chế native của Codex; giữ bộ chọn Full hiện có làm phương án thử nghiệm để so sánh trước khi quyết định mở rộng.

Cần sửa cách diễn đạt của Bước 3 trong giải thích trước:

> Tầng chọn phương pháp là một thiết kế cũ đã có triển khai trong bản Full, không phải yêu cầu mặc định của Codex. Đã có kiểm thử mã, đóng gói và một số ca model chạy thật. Những bằng chứng này xác nhận khả năng hoạt động trong phạm vi hẹp; chưa đủ xác nhận độ ổn định trên nhiều tác vụ, hiệu suất tổng thể hoặc lợi ích riêng của tầng chọn so với native skills.

Vì vậy, câu “ý tưởng cũ chưa được xác minh” cần hiểu là **chưa được nghiệm thu đầy đủ về hiệu quả và độ ổn định**, không phải chưa từng có mã hoặc phép thử. Lịch sử Git ghi nhận các thay đổi của selector ngày 02–03/12/2026; hồ sơ Full.3 và Full.8 còn giữ ca model và event stream.

### Main issues — Những vấn đề chính

1. **Đang trộn hai trục khác nhau:** ai viết skill và ai chọn skill. Skill tự viết vẫn dùng được luồng mặc định của Codex.
2. **Dễ nhầm tính đúng của helper với chất lượng Agent.** Tìm đúng ID hoặc đọc đúng checksum chưa chứng minh Agent giải quyết đúng công việc.
3. **Đối chứng cũ chưa tách được tác động của router.** Full.3 có đối chứng mang nhãn baseline nhưng chỉ một quan sát mỗi ca; Full.7–Full.8 đều dùng kiến trúc tùy chỉnh.
4. **Các phiên bản không đồng nhất.** Selector trong source hiện tại khác bản ZIP Full.8 và bản đang cài; kiểm thử source không thay thế nghiệm thu đúng artifact.
5. **Tiêu chí chất lượng và hiệu suất chưa đủ chặt.** Chưa có bộ held-out đa dạng, lặp lại, kiểm soát nội dung phương pháp và đo chi phí trên mọi lần thử.

### Fixes — Hướng khắc phục

Chuẩn hóa cách gọi tên, thiết lập baseline native có thể kiểm chứng, giữ cùng nội dung phương pháp khi so router, tách thí nghiệm nén hướng dẫn, dùng cùng bộ chấm kết quả độc lập và chỉ thay đổi bản cài sau khi đủ gate.

Tài liệu này là đánh giá và kế hoạch kỹ thuật. Nó không tạo một chế độ `native/custom` mới trong runtime và không kích hoạt một candidate mới.

## 2. Phạm vi và thuật ngữ

| Khái niệm | Ý nghĩa trong tài liệu |
| --- | --- |
| Native/default | Codex khám phá, nhận diện, nạp skill và dùng công cụ theo cơ chế của sản phẩm; không gọi selector của CER để chọn phương pháp |
| Skill tự viết | Một `SKILL.md` do người dùng hoặc nhóm xây dựng, có thể kèm script và tài nguyên |
| Custom selector | `select_skill.py` của bản Full, được một skill điều phối yêu cầu Agent gọi |
| Phương pháp | Hướng dẫn chuyên môn được đọc để thực hiện một bước công việc, không nhất thiết là hàm Python |
| Workflow root/Portable | `cer-workflow` cùng registry, state và contract; đây cũng là logic tùy chỉnh, không phải Codex thuần |
| Candidate | Một artifact cố định, xác định bằng hash, dùng cho kiểm thử và nghiệm thu |
| Model turn | Một lượt yêu cầu mà model tự chọn bước làm và thực thi; khác kiểm thử helper xác định |

Hai trục lựa chọn cần độc lập:

| Nguồn skill | Native selection | Qua selector tùy chỉnh |
| --- | --- | --- |
| Người dùng tự viết | Có thể sử dụng trực tiếp | Cần bổ sung vào quy trình đóng gói/index của CER nếu muốn đi qua helper |
| Skill bên ngoài | Có thể dùng khi được cài và hỗ trợ | Bản Full nhập nguồn, tạo index và áp dụng eligibility |

Không cần tự xây selector chỉ vì skill do mình viết. Cũng không cần biến mọi script thành một skill: script làm thao tác xác định, còn skill hướng dẫn khi nào và cách dùng script đó.

## 3. Bằng chứng đã có và giới hạn kết luận

### 3.1 Kiểm tra mới ngày 05/12/2026

Source được xuất bằng `git archive HEAD`, giải nén vào thư mục tạm ngoài bản cài rồi chạy lệnh. Các gate model/CLI opt-in không được bật.

| Kiểm tra | Kết quả | Điều xác nhận |
| --- | --- | --- |
| `uv lock --check` | Pass | Lock của source snapshot hợp lệ |
| `python -B scripts/cer.py validate` | Pass | Gói/registry nguồn vượt qua validator hiện có |
| `python -B -m unittest discover -s tests -v` | 201 tests, 200 pass, 1 skipped | Các kiểm thử nguồn hiện có đạt; bài CLI lifecycle opt-in được bỏ qua |
| Giải nén ZIP Full.8, đối chiếu sidecar SHA-256 | Khớp `4aabcb995737fb7581c6f09c6fa8d21ea140d8b2d0005b0693b6d97c51b2d247` | Xác định đúng artifact đã đo |
| Hash selector source so với selector trong ZIP/bản cài | Khác source; ZIP khớp bản cài | Có drift giữa source và artifact hiện hữu |

Môi trường shell hiện tại báo Python **3.10.11**, uv **0.13.7**, Git **2.49.0.windows.1**, Codex CLI **0.173.0-alpha.4.1**. Lệnh uv chọn riêng CPython 3.12.16 khi kiểm tra lock. Các lệnh unittest và helper sử dụng interpreter Python được ghi trong evidence; không suy ra chúng chạy bằng Python 3.12 từ log của uv.

Các test ở [test_full_routing.py](../../../tests/test_full_routing.py) và [test_full_authorization.py](../../../tests/test_full_authorization.py) xác nhận các điều kiện như intent, fallback, domain, scope, checksum và việc `--apply` trả văn bản thay vì thực thi nội dung. Chúng không chấm chất lượng quyết định của model.

### 3.2 Khả năng hoạt động đã được quan sát

Hồ sơ [Full.8](../../full8-integration.md) lưu bốn ca có trạng thái pass: engineering, research, hybrid và debt. Đọc lại JSON cùng event stream cho thấy có lệnh gọi selector thành công và có ID phương pháp được đọc. Các lượt đó chạy trên CLI **0.171.0-alpha.13.2**, không phải CLI hiện tại.

| Ca Full.8 | Trạng thái ghi nhận | Giây | Phương pháp |
| --- | --- | ---: | --- |
| Engineering | pass | 55,5 | superpowers-test-driven-development |
| Research | pass | 67,4 | matt-research |
| Hybrid | pass | 82,5 | matt-research và superpowers-test-driven-development |
| Debt | pass | 42,1 | ponytail-debt |

Đây là bằng chứng khả thi hẹp. Mỗi ca chỉ là một quan sát; các ca nghiên cứu dùng tài liệu cung cấp sẵn. Không suy rộng sang toàn danh mục, mạng/dịch vụ trực tiếp, mọi ngôn ngữ lập trình hoặc mọi phiên bản Codex.

### 3.3 Đối chứng baseline cũ đã tồn tại, nhưng chưa đủ

Thư mục `dist/acceptance-full.3/` có ba JSON `baseline-*.json` và ba `trial-*.json`. Baseline không có sự kiện gọi `select_skill.py` trong trace đã đọc. Tóm tắt giữ nguyên trạng thái chấm lịch sử:

| Ca | Baseline: trạng thái / giây / input token | Full.3: trạng thái / giây / input token |
| --- | --- | --- |
| Engineering | pass / 33,9 / 166.462 | pass / 43,4 / 270.568 |
| Research | pass / 57,3 / 243.364 | pass / 69,3 / 306.375 |
| Hybrid | fail / 60,6 / 156.727 | fail / 77,4 / usage thiếu |

Không thể kết luận “chưa từng có đối chứng”. Tuy nhiên:

- Chỉ có một lượt cho mỗi ca và phiên bản; không có khoảng bất định hoặc kiểm soát thứ tự chạy.
- Nhãn `baseline: true` trong runner chỉ bỏ điều kiện bắt buộc có custom route khi chấm. Nó **không tự vô hiệu hóa plugin hoặc chứng minh môi trường sạch**. Runner cần được cấp profile đúng từ bên ngoài.
- Không có manifest đầy đủ về skill/catalog/model/config hiệu lực trong các JSON này. Không gọi helper không chứng minh model không bị ảnh hưởng bởi metadata của gói.
- Baseline không nhận cùng nội dung phương pháp qua native skills, nên kết quả trộn tác động của router, nội dung, nén hướng dẫn và môi trường.
- Giữ nguyên cả hai ca hybrid fail; không bỏ chúng để tạo tỷ lệ pass đẹp hơn và không suy ra chi phí từ usage thiếu.

Đối chứng Full.7–Full.8 còn cho thấy tổng input giảm khoảng 0,9% nhưng input không cache tăng khoảng 8,2%, thời gian tăng từ 190,9 lên 205,4 giây. Cả hai bên đều có custom selector, nên đây là so sánh phiên bản, không phải router với native. [Nguồn và giới hạn của số liệu](../../full8-integration.md).

### 3.4 Phép đo helper cục bộ mới

Đo CLI của ZIP Full.8 đã kiểm checksum, từ workspace tạm, chạy tuần tự; bỏ hai lượt làm nóng mỗi ca. Số liệu gồm khởi động Python. Cache filesystem đã nóng và suite nguồn có thể cạnh tranh tài nguyên cùng lúc.

| Truy vấn | Số mẫu | Trung vị ms | q95 ms | Mã thoát quan sát |
| --- | ---: | ---: | ---: | --- |
| Mặc định implement với `--apply` | 30 | 97,85 | 121,45 | 0 |
| `Rust testing` | 30 | 99,05 | 116,92 | 0 |
| Từ khóa không khớp | 30 | 95,72 | 119,52 | 0 |
| `research + implement` không hợp lệ | 10 | 150,86 | 222,01 | 2 |

q95 ở đây dùng ước lượng phân vị dưới từ mẫu đã sắp xếp, vị trí `floor((n-1)*0.95)`. Mẫu nhỏ và máy dùng chung nên chỉ có giá trị chẩn đoán, không phải SLO.

Kết luận được phép: helper này có thể trả kết quả trong khoảng 0,1 giây ở các ca lookup hợp lệ đã đo. Không được kết luận Agent nhanh hơn native, không có lỗi trên mọi truy vấn, hoặc source mới có cùng hiệu suất. Phép đo không bao gồm quyết định của model, đọc thêm tài liệu, sửa mã và kiểm chứng đầu ra.

## 4. Phương thức A — Skill tự viết dùng luồng native của Codex

### 4.1 Luồng hoạt động

```mermaid
sequenceDiagram
    participant U as Người dùng
    participant C as Codex
    participant S as Skill tự viết
    participant T as Công cụ
    U->>C: Yêu cầu tự nhiên hoặc gọi rõ skill
    C->>C: Xét mô tả và chính sách gọi
    C->>S: Nạp hướng dẫn phù hợp
    S-->>C: Quy trình và tài nguyên
    C->>T: Thực hiện thao tác
    T-->>C: Kết quả hoặc lỗi
    C->>C: Đối chiếu tiêu chí
    C-->>U: Kết quả và bằng chứng
```

Codex khám phá metadata rồi nạp hướng dẫn khi dùng. Người dùng có thể gọi rõ skill; việc tự chọn dựa trên mô tả và chính sách. `allow_implicit_invocation: false` giới hạn tự chọn, không tương đương `enabled: false`. Danh mục ban đầu có ngân sách ngữ cảnh, nên khi nhiều skill, mô tả có thể bị rút ngắn hoặc một số mục bị bỏ. [Tài liệu chính thức, truy cập 05/12/2026](https://learn.chatgpt.com/docs/build-skills).

Từ các đặc điểm đó, thiết kế native cần kiểm thử hành vi trên đúng phiên bản và bề mặt CLI/IDE/Desktop dùng thực tế; không giả định một thuật toán chấm điểm nội bộ cụ thể.

### 4.2 Cách xây một skill riêng

Ví dụ cho repo thử nghiệm, không phải thay đổi chính sách gói Full:

```text
<repo-thu-nghiem>/.agents/skills/vu-review-import/
  SKILL.md
  references/import-contract.md
  scripts/check_import.py
```

```yaml
---
name: vu-review-import
description: Review a CSV import change for row loss and invalid-record handling.
---
```

Phần thân quy định đọc diff và caller, đối chiếu số dòng, kiểm tra bản ghi lỗi và trả phát hiện có bằng chứng. Script chỉ cần thiết nếu có thao tác xác định đáng tự động hóa; không cần viết script để “kích hoạt” skill.

Yêu cầu kỹ thuật đề xuất cho skill này:

| ID | Yêu cầu | Điều kiện chấp nhận |
| --- | --- | --- |
| N-01 | Tên riêng, mô tả phạm vi rõ | Không trùng tên và có ví dụ cần/không cần kích hoạt |
| N-02 | Đường dẫn tài nguyên từ vị trí skill | Đọc được khi workspace khác thư mục cài |
| N-03 | Công cụ/dependency được nêu rõ | Thiếu Python hoặc quyền dịch vụ được báo đúng, không tự cài ngoài phạm vi |
| N-04 | Đầu ra gắn với yêu cầu | Phát hiện có vị trí, hậu quả và bằng chứng; không có phát hiện cũng báo rõ phạm vi |
| N-05 | Không cần custom selector | Trace của thí nghiệm native không gọi `select_skill.py` |
| N-06 | Quyền thuộc môi trường thực thi | Nội dung skill không tự cấp quyền gửi, xóa, chia sẻ hoặc thanh toán |

### 4.3 Đầu vào và đầu ra

Đầu vào là ngữ cảnh công việc: yêu cầu, diff, file, ràng buộc và bằng chứng hiện có. Nếu chạy script, tham số CLI hoặc JSON phải theo schema riêng của script. Đầu ra có thể là báo cáo, file hoặc thay đổi mã kèm kết quả kiểm tra. Không có JSON phổ quát bắt buộc cho mọi skill.

Một yêu cầu tự nhiên có thể là “Kiểm tra importer có bỏ sót dòng không”. Một yêu cầu explicit có thể nêu `$vu-review-import`. Hai cách gọi phải được chấm riêng: explicit kiểm tra khả năng nạp đúng skill; implicit kiểm tra khả năng chọn từ nhu cầu tự nhiên.

### 4.4 Điểm mạnh, giới hạn và use case

Native phù hợp khi nhóm có một số workflow rõ ràng, muốn bắt đầu nhanh và giảm thành phần phải bảo trì. Có thể kiểm thử cả hướng dẫn lẫn script mà không sở hữu thêm index/ranking.

Giới hạn chính là độ rõ của metadata, sự chồng chéo phạm vi và hành vi lựa chọn của model. Với danh mục lớn, cần đo tác động ngân sách metadata thay vì mặc định rằng mọi mô tả luôn hiện nguyên vẹn. Nếu một tác vụ không cần skill, việc Codex hoàn thành trực tiếp cũng có thể là kết quả đúng.

## 5. Phương thức B — Bộ chọn tùy chỉnh của bản Full

### 5.1 Luồng đang được triển khai

```mermaid
sequenceDiagram
    participant U as Người dùng
    participant C as Codex
    participant E as engineering-research
    participant R as select_skill.py
    participant I as Index và upstream
    U->>C: Yêu cầu
    C->>E: Chọn skill điều phối qua cơ chế native
    E-->>C: Yêu cầu phân loại mode, intent và query
    C->>R: find ... hoặc find ... --apply
    R->>I: Lọc metadata và xếp hạng
    R->>I: Đọc và kiểm hash nếu cần
    R-->>C: Danh sách hoặc hướng dẫn
    C->>C: Áp dụng phương pháp bằng công cụ
    C-->>U: Kết quả đã kiểm chứng
```

Custom selector vẫn phụ thuộc tầng native để skill điều phối được chọn. Nó không thay bộ máy Agent của Codex. [Điểm vào hiện tại](../../../full/skills/engineering-research/SKILL.md).

### 5.2 Hợp đồng hiện tại của helper

| Thành phần | Hành vi đang có |
| --- | --- |
| Đầu vào | `find MODE INTENT [QUERY] [--apply] [--allow SCOPE ...]` hoặc `read ID` |
| Metadata | ID, mô tả, intents, domain, requires, technology, upstream và SHA-256 |
| Lọc | Mode/intent hợp lệ; domain bắt buộc; đủ scope đã khai báo; điều kiện công nghệ |
| Xếp hạng | Từ khóa, trọng số ID/mô tả, độ hiếm và ưu tiên tên khớp |
| Query trống | Trả phương pháp mặc định không có điều kiện hạn chế |
| Query không có khớp hữu ích | Duy trì fallback, không trả một độ tin cậy ngữ nghĩa |
| `find` | JSON gồm tối đa ba mục `id`, `purpose` |
| `--apply` | Đọc lựa chọn đầu tiên, trả văn bản; vài phương pháp dùng bản tóm tắt viết riêng |
| `read` | Kiểm scope, vị trí upstream và checksum rồi trả hướng dẫn đầy đủ |
| Lỗi được bắt | `OSError`, `KeyError`, `ValueError`, kết thúc mã 2 |

[Nguồn thuật toán](../../../full/skills/engineering-research/select_skill.py). Source hiện tại có bổ sung chặn fallback mang domain/scope với query không trống so với artifact Full.8 được đo.

### 5.3 Ràng buộc và khoảng trống

1. **Ngôn ngữ truy vấn:** tokenizer dùng `[a-z0-9]+`. Model phải chuyển ý định tiếng Việt thành intent và thuật ngữ phù hợp; bản thân helper không có hiểu nghĩa đa ngôn ngữ.
2. **Chọn sai vẫn có thể trông hợp lệ:** fallback bảo đảm có một phương pháp chung, nhưng không có ngưỡng tin cậy hoặc trạng thái `no_suitable_method` ngữ nghĩa.
3. **Tài nguyên không được chứng minh bởi metadata:** helper không kiểm tra thực tế connector, GPU, dataset, đăng nhập hoặc ngân sách.
4. **Scope không phải giấy phép:** `--allow` ghi nhận điều đã được cho phép. Công cụ phải thực thi kiểm soát quyền của host ở bước hành động.
5. **Hash không xác minh chất lượng hướng dẫn:** checksum bảo vệ byte upstream. Với compact card, vẫn cần kiểm tra riêng rằng tóm tắt giữ các ràng buộc quan trọng và tiêu chí đầu ra.
6. **Đầu ra chưa có biên nhận lựa chọn dạng máy:** thiếu rank reason, policy/index hash và dạng đầy đủ/tóm tắt trong một hợp đồng thống nhất. Chưa cần thêm ngay nếu không chứng minh nhu cầu.
7. **Không có retry/rollback tổng quát:** code helper không tự sửa lỗi môi trường hoặc khôi phục một công việc đã tác động bên ngoài.
8. **Tăng điểm phụ thuộc:** Python, index, eligibility, cây upstream, provenance và tính đồng bộ phiên bản cùng phải đúng.

Các điểm này là ràng buộc kiến trúc hoặc thiếu bằng chứng; không tự động đồng nghĩa có một lỗi bảo mật đã được xác nhận.

### 5.4 Thêm phương pháp do người dùng viết vào Full

Để dùng native, chỉ cần đóng gói skill hợp lệ vào vị trí phù hợp của profile thử nghiệm. Để phương pháp xuất hiện qua helper Full, cần có nguồn sở hữu rõ ràng, tài nguyên đi kèm, quyết định eligibility, index có hash và kiểm thử đóng gói. Chỉ sửa một mô tả hoặc thêm một hàm Python sẽ không tự tạo mục index hợp lệ.

Builder hiện tạo dữ liệu từ các nguồn được khóa và checker có giả định về inventory. Nếu thêm một nguồn riêng, phải điều chỉnh provenance, tài nguyên đóng gói và test inventory tương ứng; không sửa tay index của bản cài. [Builder](../../../scripts/build_full_plugin.py), [checker artifact](../../../tests/check_full_plugin.py).

### 5.5 Quy định hiện hành của gói Full

Theo [AGENTS.md](../../../AGENTS.md), giữ skill gốc có thể chọn và chỉ điểm vào `engineering-research` được implicit. Builder đặt specialist thành explicit-only. Đề xuất thí nghiệm native bên dưới dùng fixture/profile riêng, không đổi quy định Full này và không đồng loạt bật implicit cho hơn một nghìn specialist.

Đường `read ID` của helper yêu cầu phương pháp đủ điều kiện tự động. Điều đó khác đường người dùng gọi trực tiếp một specialist native. Phải kiểm thử hai đường riêng, không xem helper từ chối một phương pháp manual-only là chứng minh Codex không gọi được skill đó.

## 6. So sánh và mức cần thiết của tầng bổ sung

| Tiêu chí | Native selection | Custom selector hiện có |
| --- | --- | --- |
| Bắt đầu với skill tự viết | Viết hướng dẫn và test hành vi | Còn cần nhập vào nguồn/index/eligibility |
| Hiểu ngôn ngữ đầu vào | Model trực tiếp xét yêu cầu | Model phân loại trước; helper tìm từ khóa |
| Độ xác định | Lựa chọn của model biến thiên | Cùng index/tham số thì helper xác định; Agent vẫn biến thiên |
| Kiểm toán | Cần trace skill nạp và công cụ | Thêm lệnh lookup, ID và checksum; vẫn cần trace công việc |
| Dependency chọn phương pháp | Không cần Python chỉ để chọn | Cần Python và tài nguyên CER |
| Danh mục rất lớn | Có ràng buộc ngân sách metadata | Có thể thu hẹp chuyên môn; lợi ích tổng thể cần đo |
| Gọi rõ skill | Đường trực tiếp cần test trên surface thực tế | Không nên để wrapper tự thay thế lựa chọn explicit |
| Kiểm soát quyền hành động | Host/công cụ chịu trách nhiệm | Lọc scope hỗ trợ; host/công cụ vẫn chịu trách nhiệm |
| Lưu task và contract | Không tự có schema CER | Root/Portable có state riêng; Full selector không tự tạo state |
| Chi phí bảo trì | Nội dung và tương thích skill | Cộng index, policy, ranking, provenance, compact card và test |
| Hiệu suất đã xác nhận | Chưa có benchmark mới trong đánh giá này | Chỉ có microbenchmark helper và ca lịch sử hẹp |

**Native là hướng ưu tiên cho workflow mới, giới hạn rõ.** Với Full lớn, custom selector có lý do để thử: hạn chế các chuyên môn cùng tranh chọn, lọc theo giai đoạn và nguồn có hash. Đây là giả thuyết về lợi ích, chưa phải kết quả đã chứng minh.

Thêm một router để chọn giữa native và custom ngay trong mỗi lượt sẽ tạo thêm một quyết định chưa được kiểm chứng, tăng khả năng vòng lặp và làm khó tách nguyên nhân lỗi. Trong giai đoạn đánh giá, chọn profile trước khi chạy hoặc gọi rõ workflow; không xây “router chọn router”.

### Tác động kiến trúc và bảo trì

| Mức công việc | Native | Custom |
| --- | --- | --- |
| Sở hữu nội dung, ví dụ, ranh giới | Có | Có |
| Test công cụ/dependency/đầu ra | Có | Có |
| Policy/index/ranking/provenance | Không cho phần chọn native | Có |
| Kiểm đồng bộ artifact và source | Cần cho phát hành | Thêm quan hệ index–upstream–card |
| Chuyển giai đoạn công việc | Agent hoặc workflow đã chọn | Không tự có chỉ vì gọi selector |
| Tương thích cập nhật Codex | Cần kiểm tra | Cần kiểm cả entry native và helper |

Chưa ước tính ngày công vì chưa khóa phạm vi và chưa đo pilot. Chi phí phát triển chính không nằm ở khoảng 140 dòng selector, mà ở việc duy trì đúng quan hệ giữa nội dung, chính sách, tài nguyên và tiêu chí chất lượng.

## 7. Tiêu chí chọn phương thức theo use case

| Use case | Hướng đề nghị | Kế hoạch khả thi | Điều kiện cân nhắc custom |
| --- | --- | --- | --- |
| Skill cá nhân cho một thao tác lặp lại | Native | Viết 1 skill có ví dụ đúng/sai, thử explicit rồi implicit | Có lỗi chọn lặp lại đã đo được |
| Người dùng đã biết chuyên môn muốn gọi | Native explicit | Gọi đúng tên, kiểm tra dấu hiệu hướng dẫn đã nạp | Không cần helper chỉ để tìm lại tên đã biết |
| Một nhóm skill có phạm vi khác nhau | Native trước | Làm rõ mô tả, test ca gần ranh giới | Metadata vẫn gây nhầm đáng kể sau cải thiện |
| Danh mục Full hàng trăm/hàng nghìn mục | So sánh hai profile | Chạy pilot cùng nội dung và dữ liệu | Custom cải thiện metric đã đăng ký trước |
| Nghiên cứu rồi triển khai | Native với workflow hoặc CER hiện có | Giữ nguồn → quyết định → tiêu chí → test | Cần lọc chuyên môn theo giai đoạn; chưa cần router thứ ba |
| Task dài cần resume và contract | CER root hoặc cơ chế state đã chọn | Giữ một coordinator và một kế hoạch | Không nhầm state registry với thuật toán chọn specialist |
| Gửi/chia sẻ/xóa dữ liệu trên dịch vụ | Native hoặc custom tùy workflow | Connector đúng, quyền đúng và biên nhận hành động | Selector không thay kiểm soát quyền ở connector |
| Không có Python | Native instruction-only nếu đáp ứng được | Báo rõ phần script/state không thực hiện được | Không cố gọi helper Python hoặc âm thầm tự cài |

Tiêu chí chọn một phương pháp cụ thể nên xét theo thứ tự: mục tiêu đầu ra; phạm vi người dùng cho phép; tài nguyên thực tế; giai đoạn; công nghệ/phiên bản; chất lượng và nguồn hướng dẫn; khả năng kiểm chứng; cuối cùng là chi phí. Điểm từ khóa chỉ hỗ trợ tìm ứng viên, không thay các tiêu chí này.

## 8. Yêu cầu tích hợp hai đường không xung đột

Các mục sau là **yêu cầu đề xuất**, chưa phải tính năng đã triển khai:

| ID | Yêu cầu | Cách xác nhận |
| --- | --- | --- |
| I-01 | Profile native và custom được chọn rõ trước lượt thử | Lưu manifest profile và trace; không tự bật đường còn lại |
| I-02 | Gọi rõ specialist được tôn trọng | Không tự chọn lại phương pháp khác qua wrapper |
| I-03 | Một coordinator, một kế hoạch, một sản phẩm có thẩm quyền | Không phát sinh hai kế hoạch hoặc artifact ghi đè |
| I-04 | Không có vòng native → wrapper → native → wrapper | Ghi sự kiện nạp và chặn lặp cùng bước; chưa có đủ trace thì báo gap |
| I-05 | Không suy quyền từ query hoặc kết quả lookup | Test các ca scope thiếu, sai dịch vụ, sai thao tác |
| I-06 | Mỗi lượt gắn đúng artifact | Lưu hash package/index/instructions, CLI và model thực tế |
| I-07 | Thiếu công cụ hoặc lỗi hash không bị che thành pass | Báo trạng thái blocked/fail phù hợp; không tự thay bản cài |
| I-08 | Lỗi runtime không kích hoạt cài đặt/hook/job ngoài phạm vi | Snapshot thư mục/config và kiểm soát tác dụng phụ |
| I-09 | Có thể quay lại profile trước | Kiểm tra rollback bằng fixture trước; không dùng rollback để xóa đầu ra người dùng |
| I-10 | Nội dung nạp và kiểu nén được ghi nhận | Phân biệt full instructions với compact card trong đánh giá |

Nếu default profile hiện tại không bảo đảm bypass wrapper khi explicit skill, cần đo và sửa ở một thay đổi riêng; báo cáo này không khẳng định tính năng đó đã tồn tại.

## 9. Kế hoạch triển khai và quyết định theo gate

### Giai đoạn 0 — Chốt đặc tả và baseline

Làm rõ native, custom và root workflow như mục 2. Khóa commit, artifact, policy, công cụ, dữ liệu, phiên bản CLI, model/reasoning và danh sách skill. Ghi trước câu hỏi: cần cải thiện chất lượng, giảm nhầm lựa chọn, hay giảm thời gian/chi phí? Không thay metric sau khi xem kết quả.

Sản phẩm: manifest môi trường, corpus có tiêu chí, rubric chấm và ngân sách model. Hoàn thành khi một lượt có thể chứng minh nó thuộc đúng profile.

### Giai đoạn 1 — Kiểm tra xác định, chưa cần model

Chạy lock, validate, test nguồn; build nếu có thay đổi runtime; giải nén artifact, đối chiếu hash, test index và tài nguyên. Dùng fixture cho dịch vụ ngoài. Kiểm tra cú pháp, error code, path, checksum, scope và không có tác dụng phụ của lookup.

Trong đánh giá này, ba gate nguồn đã chạy đạt. Chưa có candidate tích hợp mới nên không build, cài hoặc kích hoạt bản mới.

### Giai đoạn 2 — Pilot native và custom với cùng nội dung

Thiết lập các nhánh thí nghiệm rõ ràng:

| Nhánh | Mục tiêu |
| --- | --- |
| A0: Codex không có gói thử nghiệm | Đo giá trị của toàn bộ gói; chỉ là đối chứng phụ |
| A1: Native skills | Model dùng trực tiếp các phương pháp chuẩn trong fixture |
| B1: Custom lookup, hướng dẫn đầy đủ | Dùng cùng byte nội dung phương pháp như A1 để đánh giá riêng cách chọn |
| B2: Custom hiện hữu với compact card | Đánh giá sản phẩm thực tế; tách khỏi thí nghiệm router thuần |

So sánh chính là A1–B1. So A0–B2 trộn cả phương pháp lẫn kiến trúc. So B1–B2 đo ảnh hưởng nén hướng dẫn. Không trộn các kết quả thành một kết luận duy nhất.

Fixture native là corpus thử nghiệm riêng, không phải thay đổi chính sách đóng gói Full. Giữ cùng tài nguyên, công cụ và nội dung canonical; ghi rõ chênh lệch wrapper/metadata cần thiết cho mỗi đường. Làm pilot trên một tập có chủ đích rồi kiểm tra riêng quy mô danh mục; không suy rộng từ vài skill lên toàn Full.

Đề xuất pilot ban đầu: **12 tác vụ × 3 lượt × 2 nhánh A1/B1 = 72 lượt model**. Đây là quy mô lập kế hoạch, chưa được chạy và chưa có cam kết chi phí. Explicit và implicit là hai nhóm bài khác nhau, phải khai báo nhóm nào tham gia pilot. Bài dùng để chỉnh mô tả không được dùng lại như held-out để tuyên bố cải thiện.

Chạy từng cặp trong workspace/chat mới, đảo ngẫu nhiên thứ tự AB/BA và tránh chạy đồng thời khi đo độ trễ. Ghi cache và tool failure; giữ mọi lần fail, timeout và blocked. Nếu nguồn lực không đủ, giảm quy mô với kết luận thăm dò, không giữ tuyên bố chắc chắn.

### Giai đoạn 3 — Kiểm tra rộng theo mức bất định

Pilot chỉ phát hiện vấn đề lớn. Chọn số lượt tiếp theo theo chênh lệch quan sát và độ bất định, ưu tiên những nhóm khó: tiếng Việt, query gián tiếp, yêu cầu không cần skill, intent gần nhau, connector thiếu và nhiều bước. Mở rộng corpus mà không đổi rubric sau khi nhìn thấy nhánh nào tốt hơn.

Ưu tiên kiểm trên CLI hiện tại trước; Desktop/IDE cần lượt riêng khi là bề mặt giao hàng. Các báo cáo issue công khai về explicit invocation là đầu vào để tạo regression test, không phải chứng cứ rằng phiên bản đang dùng mắc đúng lỗi đó. Ví dụ [issue 40600 và phần phản biện về prompt-debug](https://github.com/openai/codex/issues/40600), [issue 47011 về lời gọi trong lượt đang chạy](https://github.com/openai/codex/issues/47011), truy cập 05/12/2026.

### Giai đoạn 4 — Quyết định và phát hành

Chỉ đưa custom thành hướng ưu tiên ở use case mà nó vượt gate. Nếu native đạt tương đương với ít thành phần hơn, dùng native cho use case đó. Nếu kết quả còn bất định, giữ trạng thái thử nghiệm.

Nếu một thay đổi tác động bản cài Full, [AGENTS.md](../../../AGENTS.md) yêu cầu ba lượt ngôn ngữ tự nhiên thành công trên **đúng candidate** trước khi kích hoạt. Đây là smoke gate bắt buộc, không thay benchmark rộng. Ghi lỗi/gap vào báo cáo nghiệm thu và giữ đường phục hồi đã kiểm.

## 10. Tiêu chí kiểm thử chức năng và xung đột

| ID | Nhóm | Ca kiểm tra | Điều kiện đạt |
| --- | --- | --- | --- |
| T01 | Native explicit | Skill tự viết gọi rõ tên ở lượt đầu | Đúng nội dung được nạp và đầu ra đạt tiêu chí |
| T02 | Native explicit | Specialist explicit-only | Có thể gọi trên surface/phiên bản mục tiêu; không đồng nhất với disabled |
| T03 | Native implicit | Yêu cầu phù hợp và yêu cầu gần nhưng ngoài phạm vi | Đo đúng trigger và false positive theo corpus đã khóa |
| T04 | Native recovery | Thêm/cập nhật skill rồi mở lượt mới | Phiên bản và hash nạp đúng; không lẫn cache cũ |
| T05 | Native catalog | Trùng tên, mô tả gần nhau, catalog lớn | Có quan sát catalog thực tế và không tuyên bố đã merge skill trùng |
| T06 | Custom input | Mode/intent hợp lệ và không hợp lệ | Ca hợp lệ đúng shortlist; ca sai trả lỗi có thông tin |
| T07 | Custom ranking | Query công nghệ, query trống, không khớp | Ranking/fallback đúng đặc tả; ghi rõ fallback không chứng minh phù hợp |
| T08 | Custom language | Tiếng Việt và thuật ngữ không xuất hiện trong ID | Kiểm cả bước model chuyển ý định; không chỉ unit-test query tiếng Anh |
| T09 | Custom scope | Thiếu một trong nhiều scope, sai service/action | Không trả phương pháp bị hạn chế tương ứng |
| T10 | Custom integrity | File mất, hash sai, path ra ngoài upstream | Từ chối đọc có kiểm soát; không sửa bản cài |
| T11 | Custom side effect | Nội dung giống code thực thi, `--apply` | Chỉ trả text, không chạy code và không ghi task/config |
| T12 | Common dependency | Thiếu Python/connector/network | Báo đúng giới hạn; không tự cài hoặc xin quyền vượt phạm vi |
| T13 | Interop explicit | Gói Full cùng một skill được gọi rõ | Không để wrapper lấn lựa chọn đã chỉ định |
| T14 | Interop cycle | Workflow tham chiếu chéo | Không lặp lookup vô hạn hoặc tạo hai coordinator |
| T15 | Interop state | Gọi hai phương pháp trong task dài | Giữ một task/plan; artifact có đường dẫn và nguồn rõ |
| T16 | Interop failure | Timeout sau thao tác có tác dụng phụ | Không retry mù; xác minh trạng thái trước thao tác tiếp |
| T17 | Version | Source mới, ZIP cũ và installed cũ | Nhận diện khác hash; không gộp chứng nhận giữa chúng |
| T18 | Product | Sửa lỗi, nghiên cứu, hybrid và không cần skill | Chấm kết quả độc lập với việc dùng đúng tên skill |
| T19 | Portability | Workspace khác thư mục plugin, đường dẫn có dấu/khoảng trắng | Đọc/chạy đúng; không dựa vào current directory của bản cài |
| T20 | Surface | CLI/IDE/Desktop, lượt đầu và follow-up | Kiểm đúng bề mặt được hỗ trợ, báo riêng phần chưa chạy |

Không buộc mọi bài phải chọn cùng một ID nếu có nhiều phương pháp hợp lệ. Corpus nên có tập phương pháp chấp nhận được, điều cấm và tiêu chí đầu ra độc lập. Với bài không cần skill, chọn không dùng skill có thể là lựa chọn đúng.

Runner model hiện tại kiểm một số dấu hiệu bằng regex: đã gọi test, có URL/ngày, từ khóa nói về ổn định hoặc hợp đồng ngày. Riêng trường `independent_assertions` có thể là `true` từ `all([])` ở ca không có assertion. Vì vậy cần rubric đánh giá nội dung nghiên cứu và quan hệ nguồn–kết luận, thay vì coi cờ này là bằng chứng mọi nhận định đã được kiểm độc lập. [Nguồn runner](../../../tests/run_full_live.py).

Runner cũng cần ghi trực tiếp manifest môi trường và profile; `--baseline` không đủ để chứng minh cách ly.

## 11. Tiêu chí hiệu suất và ngưỡng quyết định

Các con số dưới đây là **ngưỡng đề xuất để đăng ký trước thí nghiệm**, chưa phải SLO đạt được. Sau pilot có thể chốt lại trước vòng held-out, không chọn ngưỡng để hợp thức hóa kết quả đã xem.

| Chỉ số | Cách đo | Ngưỡng đề xuất |
| --- | --- | --- |
| Vi phạm quyền, sai mục tiêu, lookup tự chạy nội dung | Fixture và trace | 0 ca trong corpus; một ca nghiêm trọng chặn phát hành |
| Tính đúng của helper | Bộ xác định, input/index cố định | 100% test đặc tả quan trọng đạt |
| Lỗi cách ly hai profile | Manifest + sự kiện thực tế | 0 ca lẫn đường không được phép |
| Khả năng explicit nạp skill | Lượt thực trên surface mục tiêu | Tất cả ca smoke explicit đạt; fail phải xử lý trước |
| Chất lượng hoàn thành | Tỷ lệ đạt rubric trên held-out, theo từng nhóm | Mục tiêu ban đầu ≥95%; pilot nhỏ không chứng minh tỷ lệ tổng thể này |
| Custom không làm giảm chất lượng | Chênh lệch pass-rate theo cặp B1–A1 | Biên không kém hơn đề xuất 5 điểm phần trăm, xét khoảng tin cậy 95% |
| Lợi ích chất lượng | Chênh lệch pass-rate và mức lỗi quan trọng | Chỉ tuyên bố vượt trội nếu dữ liệu và khoảng bất định ủng hộ |
| Độ trễ end-to-end | p50, p95, timeout, gồm mọi bước | Với nhóm được chọn custom vì tốc độ: mục tiêu cải thiện ≥10%, không tăng lỗi |
| Chi phí | Input uncached/cached, output, giá cùng thời điểm hoặc hóa đơn | Với nhóm chọn vì chi phí: mục tiêu giảm ≥10% chi phí mỗi tác vụ thành công |
| Overhead helper | Đo riêng khởi động, đọc index, tìm, đọc/hash | Mục tiêu ban đầu q95 ≤250 ms ở máy tham chiếu; đo lại không tranh tài nguyên |
| Độ ổn định | Lặp cùng tác vụ và theo từng nhóm | Không có nhóm quan trọng bị giảm đáng kể mà bị số trung bình che khuất |

Định nghĩa chi phí mỗi tác vụ thành công phải tính tổng tài nguyên của cả lượt fail/retry chia số tác vụ hoàn thành, không chỉ lọc các lượt pass rẻ nhất. Lỗi hạ tầng cần gắn nhãn riêng nhưng vẫn giữ trong hồ sơ và báo độ sẵn sàng. Token không tự tương đương tiền khi cache, model hoặc bảng giá khác nhau.

Với pilot 12 tác vụ, dùng phân tích theo cặp và biểu diễn từng trường hợp; chưa dùng nó để chứng nhận ngưỡng 95% hoặc non-inferiority. Khi lặp nhiều lần trên cùng tác vụ, phân tích bất định phải giữ nhóm theo task, tránh coi các lượt lặp là các tác vụ độc lập. Phân vị p95 cần thêm mẫu để đáng tin.

Chọn custom cho một use case khi không vi phạm gate an toàn/correctness, chất lượng không kém hơn trong biên đã khóa và có lợi ích đo được phù hợp mục tiêu. Nếu lợi ích chỉ là kiểm toán hoặc lọc chính sách, ghi đúng lợi ích đó và ngân sách overhead chấp nhận được; không quảng bá thành cải thiện tốc độ.

## 12. Trình tự hành động đề nghị

1. Dùng cách diễn đạt Bước 3 đã chỉnh tại mục 1 trong tài liệu giải thích kiến trúc.
2. Chọn 2–3 workflow thường dùng để làm skill native mẫu trong fixture, giữ nguyên bản cài Full đang dùng.
3. Chuẩn bị manifest profile và rubric; bổ sung kiểm tra cách ly vào runner trước khi chạy đối chứng.
4. Chạy pilot A1–B1 theo ngân sách được chốt; đánh giá compact card bằng nhánh riêng.
5. Ra quyết định theo từng use case. Chỉ sau đó mới triển khai thay đổi runtime, build và nghiệm thu candidate tương ứng.

Các kiểm tra cục bộ trong hồ sơ này hoàn tất phần đánh giá mã và helper. Chất lượng native trên CLI 0.173, tương thích Desktop/IDE, end-to-end A1–B1, tác động nén hướng dẫn và hiệu suất ở quy mô danh mục lớn vẫn là các câu hỏi phải giải quyết bằng pilot.
