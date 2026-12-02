# Full.8 — nguồn, phạm vi và nghiệm thu

Full.8 đã cài bổ sung bốn phương pháp từ Ponytail vào cùng plugin hiện có. Nguồn khóa theo nhánh main, commit `ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10`, giấy phép MIT, Copyright (c) 2026 DietrichGebert. `full/ponytail.lock.json` liệt kê checksum của sáu tệp nhập. Giấy phép, README và bốn SKILL.md nguyên gốc nằm trong artifact. Bộ chọn giữ tên riêng và thêm bốn intent theo giai đoạn.

| Khoảng trống | Phương pháp, đầu vào và đầu ra | Điều kiện kiểm tra |
|---|---|---|
| Chưa có lựa chọn ưu tiên tái sử dụng trước mở rộng | minimize — yêu cầu và code liên quan → thay đổi nhỏ nhất đủ hợp đồng | đọc caller, kiểm tra khả năng dùng lại, giữ kiểm tra lỗi/biên |
| Review chưa phân biệt diff với toàn repo | change-review — diff và caller → phát hiện có vị trí, hậu quả và sửa đề xuất | theo được đường chạy liên quan, có chứng cứ |
| Audit toàn repo cần giới hạn và thứ tự ưu tiên | repo-audit — entry points và luồng dữ liệu → phát hiện xếp theo tác động | inspection read-only, scope được báo rõ |
| Chưa có sổ nợ từ chú thích code | debt — nguồn chứa shortcut:/ponytail: → location, hậu quả, điều kiện loại bỏ | phân biệt chú thích thực với ví dụ và file sinh |

Ponytail hỗ trợ bước hiện tại và dùng chung kế hoạch của coordinator. Scope bổ sung trong bản discoverable có ghi rõ giới hạn. `--apply` dùng bản tóm tắt CER sau khi kiểm tra checksum gốc. `read` trả bản phương pháp đầy đủ. Bộ cài, hooks, giao diện band và trợ giúp cấu hình theo host của Ponytail không tham gia runtime. Gain báo benchmark của upstream chưa phải phép đo trên Codex ở đây; help và gain được loại khỏi phần nhập.

## 19 tham chiếu

`full/reference-supplements.json` đóng gói 19 ghi chú thực hành mới. Builder kiểm tra đúng tên liên kết ở bản gốc, chặn ghi đè, ghi chú tại đúng thư mục, giữ nguyên byte upstream và lưu checksum riêng ở `reference-supplements.json` của artifact. Ghi chú nói rõ đây là nội dung CER. Kiểm tra bản cài xác nhận cả 19 đường dẫn và nguồn local còn đọc được. Nội dung đối chiếu các nguồn sở hữu phương pháp; API và benchmark chuyên ngành vẫn phải xác minh ở revision/tài nguyên sử dụng.

## Token Full.6 và Full.7

Tổng input tăng 656.812 → 757.043, tương đương 15,3%, qua ba quan sát. Luồng kết hợp chiếm 67.813/100.231 token tăng thêm. Số lệnh shell theo Engineering/Research/Hybrid đổi từ 8/6/12 thành 9/9/18. Engineering của Full.7 đọc thêm toàn bộ helper (6.431 ký tự). Hybrid dựng một module thay thế để kiểm tra baseline rồi chạy nhiều kiểm tra riêng. Các sự kiện này giải thích một phần phát sinh context; một lượt mỗi ca không đủ tách riêng ảnh hưởng model, cache và lệnh.

Full.8 ghi rõ cú pháp query tùy chọn để tránh đọc mã helper chỉ để biết cách gọi, khuyến khích dùng kết quả đã đọc, tập trung đoạn nguồn và gộp kiểm tra độc lập. Quy tắc vẫn giữ test lỗi tái hiện và test sau sửa. `scripts/compare_full_usage.py` đối chiếu cùng prompt, Codex version và source, báo token cached/uncached, output, số lệnh, số ký tự output và thời gian. Chỉ so sánh ca đã pass có usage.

Nguồn tham chiếu:
- Ponytail: https://github.com/DietrichGebert/ponytail/tree/ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10
- Constitutional AI: https://www.anthropic.com/research/constitutional-ai-harmlessness-from-ai-feedback
- FlashAttention: https://github.com/Dao-AILab/flash-attention
- Llama Guard 3: https://huggingface.co/meta-llama/Llama-Guard-3-8B
- Mamba: https://github.com/state-spaces/mamba
- NeMo Guardrails: https://github.com/NVIDIA-NeMo/Guardrails
- Ray Train và Tune: https://docs.ray.io/en/latest/train/getting-started-pytorch.html
- verl: https://verl.readthedocs.io/en/latest/sglang_multiturn/multiturn.html


## Kết quả artifact cuối

- 35 bài kiểm thử mã nguồn đạt, `uv lock --check` và `cer validate` đạt.
- Hai lần build cùng đầu vào cho SHA-256 `4aabcb995737fb7581c6f09c6fa8d21ea140d8b2d0005b0693b6d97c51b2d247`.
- Cài độc lập bằng Codex CLI 0.171.0-alpha.13.2, khám phá 1.053 skill chuyên môn và một điểm vào; registry có 914 skill được tự chọn. Đối chiếu từng skill cho checksum, định dạng và nội dung đều đạt. Kiểm tra truy vấn theo tên/giai đoạn không có ca trượt shortlist.
- 19 ghi chú giải tham chiếu đạt kiểm tra đường dẫn và checksum. 101 route có điều kiện vẫn qua kiểm tra thiếu chuyên môn/quyền. Bốn route Ponytail trả phương pháp hợp lệ mà không ghi vào thư mục cài.
- Catalog qua kiểm tra Chrome với 1.053 mục, tìm kiếm tiếng Việt, phân trang, lọc, sao chép và kích thước mobile.
- Full.8 đã thay Full.7, kiểm tra điểm vào thực tế sau cài đạt. Bản trước và cấu hình backup được giữ để phục hồi. Biên nhận ở `dist/acceptance-full.8/final/activation.json`.

| Ca chạy model thật | Kết quả | Chuyên môn đã đọc | Giây |
|---|---|---|---:|
| engineering | pass | superpowers-test-driven-development | 55.5 |
| research | pass | matt-research | 67.4 |
| hybrid | pass | matt-research, superpowers-test-driven-development | 82.5 |
| debt | pass | ponytail-debt | 42.1 |

Ca debt phát hiện giới hạn 100 hàng trong importer, ghi vị trí và hậu quả vào debt.md; kiểm tra độc lập xác nhận mã nguồn còn nguyên. Ba ca cũ kiểm tra đầu ra bằng tiêu chí giống Full.7. Các lượt bị dừng do hết credit trước khi tạm nghỉ được giữ nguyên là blocked; không tính vào pass của artifact cuối.

Bốn phương pháp Ponytail đều đã qua đường chọn/đọc; debt là phương pháp mới được chạy trong ca Codex thực tế. Tính đúng của review, audit và quyết định đơn giản hóa trên mọi dự án chưa được nghiệm thu riêng. 19 ghi chú có nguồn và phép kiểm thực hành, chưa chứng minh chạy thành công mọi GPU, model hoặc dịch vụ tương ứng. Trạng thái của từng ca và event stream giữ ở `dist/acceptance-full.8/final/`.


## Đối chứng mới trong cùng môi trường

Full.7 được chạy lại một lượt cho mỗi đề bài sau Full.8, cùng Codex CLI, cấu hình tài khoản và tài liệu đầu vào. Cả ba ca đối chứng đạt. Giữ cả lượt Full.8 ban đầu bị hết credit và lượt thử lại trước chỉnh cú pháp, nhưng chỉ dùng artifact cuối ở bảng sau; không chọn lượt có số thấp nhất.

| Ca | Input Full.7 đối chứng → Full.8 | Uncached input Full.7 → Full.8 | Shell calls Full.7 → Full.8 |
|---|---:|---:|---:|
| engineering | 270217 → 211820 | 27913 → 25452 | 9 → 7 |
| research | 325202 → 267911 | 26834 → 32007 | 12 → 7 |
| hybrid | 306889 → 414455 | 28617 → 32759 | 11 → 17 |

Tổng input 902308 → 894186 (-0.9%). Uncached input 83364 → 90218 (+8.2%). Output 6463 → 6206. Tổng giây 190.9 → 205.4. So với lượt Full.7 lịch sử (757.043 input), artifact cuối Full.8 dùng nhiều hơn 18.1% input.

Kết quả chưa chứng minh giảm chi phí hoặc độ trễ. Giảm đọc lại/helper inspection là điều chỉnh đã thực hiện; lợi ích tổng thể còn bị số bước model chọn, lượng kiểm chứng, cache và biến thiên lượt chạy chi phối. Mỗi phiên bản có một lượt trong cặp đối chứng và không kiểm soát thứ tự AB/BA. Không suy ra giá tiền từ số token hoặc lấy benchmark Ponytail của Claude làm kết quả Codex.

Các lệnh tái lập:
```text
python -B tests/check_full_plugin.py dist/codex-engineering-research-1.1.0-full.8.zip --keep-base <new-directory> --evidence <install.json>
tests/run_full_trial.ps1 -TrialRoot <new-directory> -CodexExe <codex.exe> -Evidence <results-directory>
python -B scripts/compare_full_usage.py <full7-results> <full8-results>
```
