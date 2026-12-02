# Coverage năng lực

Các mục Implemented và Merged có workflow nội bộ và check cho hợp đồng/hành vi liên quan. Phần yêu cầu phán đoán của Codex phải đối chiếu thêm với báo cáo nghiệm thu. Các test chạy recipe xác định kết quả của helper và cổng trạng thái; chúng không thay thế turn với mô hình thật.

| ID | Trạng thái | Chủ sở hữu | Kiểm tra |
| --- | --- | --- | --- |
| `package` | implemented | operations | `test_package.py`, `test_codex.py` |
| `requirements` | implemented | engineering | `test_registry.py`, `test_scenarios.py` |
| `design` | implemented | engineering | `test_scenarios.py` |
| `plan` | merged | shared | `test_state.py`, `test_scenarios.py` |
| `implementation` | implemented | engineering | `test_scenarios.py` |
| `diagnosis` | merged | engineering | `test_scenarios.py` |
| `verification` | merged | shared | `test_state.py`, `test_scenarios.py` |
| `production-review` | implemented | engineering | `test_scenarios.py` |
| `recent-discovery` | implemented | research | `test_research.py`, `test_scenarios.py` |
| `literature` | implemented | research | `test_research.py`, `test_scenarios.py` |
| `evidence` | merged | research | `test_state.py`, `test_research.py`, `test_scenarios.py` |
| `academic-writing` | implemented | research | `test_research.py`, `test_scenarios.py` |
| `experiment` | implemented | experiments | `test_experiment.py`, `test_scenarios.py` |
| `ml-methods` | implemented | experiments | `test_experiment.py`, `test_scenarios.py` |
| `codebase` | implemented | codebase | `test_graph.py`, `test_scenarios.py` |
| `state` | implemented | shared | `test_state.py`, `test_codex.py` |
| `handoff` | merged | shared | `test_state.py`, `test_scenarios.py` |
| `context` | implemented | operations | `test_state.py`, `test_runtime.py` |
| `maintenance` | implemented | operations | `test_package.py`, `test_runtime.py`, `test_codex.py` |
| `api-evolution`, `ui-accessibility`, `browser-validation`, `defensive-security`, `performance`, `delivery-operations`, `decision-records` | implemented dưới dạng workflow | engineering, shared | `test_expanded_routes.py` kiểm tra điều phối và nạp tài liệu theo giai đoạn. |
| `study-screening` | implemented | research | `test_expanded_routes.py`, `test_screening.py` |
| `paired-evaluation` | implemented | experiments | `test_expanded_routes.py`, `test_evaluation.py` |

| Nguồn | Implemented hoặc Merged | Excluded hoặc giới hạn |
| --- | --- | --- |
| openai/plugins | package, maintenance | Catalog dịch vụ, scaffold và các đăng ký upstream. |
| mattpocock/skills | requirements, design, implementation, plan, quyết định và đổi hợp đồng API | Workflow cài đặt, xuất issue tự động và carrier cho host khác. |
| obra/superpowers | plan, implementation, diagnosis, verification, handoff, quyết định và giao phiên bản | Router, gói hook và quy trình giao việc mặc định của upstream. |
| addyosmani/agent-skills | design, diagnosis, production-review, verification và workflow chuyên sâu cho API, UI, trình duyệt, bảo mật phòng thủ, hiệu năng, vận hành | Các quy trình riêng trùng năng lực, installer và hooks. Workflow sử dụng công cụ sẵn có của dự án và Codex. |
| mvanhorn/last30days-skill | recent-discovery, evidence và truy vấn Hacker News | API mạng xã hội riêng, tự động hóa và session duyệt web riêng. Provider có thể chặn live request. |
| Imbad0202/academic-research-skills-codex | literature, academic-writing, evidence, handoff và sàng lọc hai vòng | Nội dung hạn chế thương mại, team router và cơ sở dữ liệu thương mại nằm ngoài bản portable. |
| Orchestra-Research/AI-Research-SKILLs | experiment, ml-methods, evidence, sàng lọc và đánh giá theo cặp | Tool catalog, model weights, thử nghiệm trả phí hoặc GPU chưa nằm trong release. |
| Graphify-Labs/graphify | codebase | Chỉ Python import tĩnh. Đồ thị đa ngôn ngữ và semantic graph nằm ngoài release này. |
| OthmanAdi/planning-with-files | state, plan, handoff | Hook, replay transcript và con trỏ task toàn cục. |
| affaan-m/ECC | context, maintenance, diagnosis, verification, workflow kỹ thuật chuyên sâu, đánh giá theo cặp | Auto-learning, memory riêng, startup update và carrier ngoài Codex. |

Nguyên nhân kỹ thuật và ranh giới mỗi phần nằm ở [registry](../capabilities.json), [kiểm toán nguồn](source-audit.md) và [báo cáo nghiệm thu](acceptance.md).
