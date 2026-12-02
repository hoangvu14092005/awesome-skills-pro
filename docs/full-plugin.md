# Codex Engineering Research Full

Mô tả kết quả trong một chat Codex mới. Plugin chọn chuyên môn cho bước hiện tại, đọc phương pháp gốc trong gói và kiểm chứng đầu ra. Ví dụ:

- “Sửa hàm tính trung bình cho đầu vào rỗng và chạy kiểm thử.”
- “Viết một brief về cam kết độ ổn định khi sắp xếp trong Python, dẫn nguồn sơ cấp và nêu giới hạn.”
- “Tra tài liệu định dạng ngày của Python rồi triển khai bộ kiểm tra chỉ nhận YYYY-MM-DD.”

## Cấu trúc bản cài

Một marketplace, một plugin, một skill được phép kích hoạt ngầm ở `skills/engineering-research/`. Helper Python 3.10+ bên cạnh skill tra chỉ mục offline theo mục tiêu và giai đoạn. Mỗi lần trả tối đa ba ứng viên. Thao tác đọc xác minh SHA-256 rồi trả nội dung skill và đường dẫn tài nguyên gốc. Việc kết hợp các bước do Codex thực hiện. Skill chuyên môn vẫn có thể được gọi trực tiếp trong picker.

`upstreams/` giữ tài nguyên theo mười một commit đã khóa. `upstream-provenance.json` ghi nguồn và checksum. `skill-catalog.html` dùng để tra cứu thủ công khi muốn. Việc một skill có trong danh mục, đủ điều kiện tự chọn, hoặc đã chạy thành công là ba trạng thái riêng. Quy tắc đủ điều kiện theo giai đoạn nằm tại `full/eligibility.json` trong repo phát triển. Kết nối ngoài, dataset, quyền dịch vụ và runtime chuyên ngành tùy theo nhiệm vụ. Plugin không tự đăng ký hooks hoặc MCP.

## Build, cài và quay lại

    uv lock --check
    python scripts/cer.py validate
    python -B -m unittest discover -s tests -v
    python -m pip install -r full/requirements-build.txt
    python -B scripts/build_full_plugin.py
    python -B tests/check_full_plugin.py dist/codex-engineering-research-1.1.0-full.8.zip

Có thể truyền `--audit-dir PATH` vào builder để dùng Git object cache chứa đủ mười một revision. Đối chiếu SHA-256 của ZIP với sidecar. Giải nén vào thư mục riêng theo phiên bản và giữ thư mục đó sau khi cài.

    codex plugin marketplace add "<extracted-root>" --json
    codex plugin add codex-engineering-research@codex-engineering-research-full --json

Khi marketplace đã tồn tại, dùng `codex plugin marketplace remove codex-engineering-research-full` rồi đăng ký lại thư mục phiên bản đích và chạy lệnh add plugin. Để rollback, thực hiện cùng thao tác với thư mục bản trước. Mở chat mới để nạp danh mục mới. Dữ liệu công việc thuộc workspace. Giữ bản cấu hình runtime cục bộ riêng nếu đang dùng các dependency chuyên ngành.

Bản Full dùng riêng tại máy theo điều kiện của từng nguồn, bao gồm điều khoản phi thương mại của ARS. Các giấy phép gốc đi cùng cây nguồn.

## Ponytail và tài liệu bổ sung

Bản Full.8 nhập bốn phương pháp Ponytail theo commit trong `full/ponytail.lock.json` và giấy phép MIT: giảm phạm vi thay đổi, review diff kèm code liên quan, audit repo và sổ nợ `shortcut:`. Chọn tự động qua intent `minimize`, `change-review`, `repo-audit`, `debt`. Dùng yêu cầu tự nhiên như “Rà shortcut trong mã nguồn và viết sổ nợ kỹ thuật”. Chỉ áp dụng cho đầu ra hiện tại. Help/gain, giao diện band của Claude, hooks và trình cài đặt của nguồn không thuộc phần nhập.

19 ghi chú CER dưới đúng đường dẫn tham chiếu còn thiếu được liệt kê trong `reference-supplements.json`, kèm checksum, nguồn đối chiếu và phân loại. Đây là nội dung mới có hướng dẫn kiểm tra thực hành; không phải bản khôi phục tài liệu chưa tồn tại trong upstream. Các benchmark và API đặc thù vẫn cần đối chiếu phiên bản và tài nguyên thực tế.
