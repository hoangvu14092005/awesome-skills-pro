# Bảo trì README và hình minh họa

README ưu tiên đường cài Full và người dùng lần đầu. Hướng dẫn portable có mục riêng. Khi sửa số liệu, lấy mốc release đã nghiệm thu và dẫn báo cáo tương ứng. Phân biệt số skill trong gói, số đủ điều kiện tự chọn, số được Codex khám phá và số ca chạy thật.

## Ảnh bìa

Ảnh `images/engineering-research-hero.png` được tạo bằng công cụ ImageGen tích hợp ngày 03-12-2026. Đây là minh họa nhận diện repo Awesome Skills Pro, sản phẩm Codex Engineering Research. Hình đặt dưới tiêu đề README, mô tả các chuyên môn đi vào một plugin Codex và ba đầu ra Engineering, Research, Verification.

Khi đổi banner, giữ tên repo rõ, kiểm tra chữ ở kích thước README và chỉ dùng số liệu đã xác minh. “11 sources” là mốc của Full.8; cần kiểm tra lại nếu thêm nguồn. Thay file trong workspace, cập nhật alt text, allowlist và ca kiểm tra PNG. Ảnh catalog cũ đã được loại khỏi README và gói tài liệu.

Prompt cuối dùng cho ảnh bìa:

> Create one polished wide GitHub README hero banner specifically for the repository 'awesome-skills-pro', whose product is Codex Engineering Research. Panoramic 2.5:1 composition. The banner must make the repository's actual purpose immediately clear. Prominent crisp, perfectly legible typography integrated into the design, exact text: large heading 'AWESOME SKILLS PRO'; immediately below, 'Engineering + Research for Codex'; small supporting text 'ONE PLUGIN · 11 SOURCES'. Place the title in the upper-left with generous space and clear hierarchy. The illustration below and to the right is an elegant isometric software workbench: a central jade-glass plugin module clearly labeled 'CODEX', connected to a small source-code editor displaying a few abstract code lines, a stack of research papers with citation markers and a magnifying lens, and a verification panel with simple checkmarks. Three visually clear small labels identify these capabilities: 'ENGINEERING', 'RESEARCH', 'VERIFICATION'. A few organized modular skill tiles converge into the central plugin, communicating specialist methods selected for each task. Sophisticated editorial 3D rendering with tactile ivory paper, deep forest-green technical surfaces, translucent jade glass, restrained warm-metal accents, soft studio shadows and a clean warm off-white background. Balance meaningful software and research imagery with uncluttered composition. Every element should support the identity of a Codex plugin that combines engineering and evidence-based research. No bridge, no generic landscape, no robots, no humanoid brain, no invented benchmark numbers, no extra slogans, no company logos, no watermark. Keep all text and significant elements comfortably inside the canvas margins. The image should remain clear when displayed 900 pixels wide in a GitHub README.

## Sơ đồ

`images/architecture.svg` là hình vector nguyên bản, dùng màu sáng và chữ có tương phản. Cập nhật theo điểm vào, bộ chọn và đường dẫn resource thực tế trong `full/skills/engineering-research/`. Mô tả title, desc và alt text của README giúp hiểu luồng khi hình không hiển thị.

Mermaid trong README mô tả ba luồng nghiệp vụ. Khi thay node hoặc cạnh, kiểm tra cú pháp, giữ nhãn ngắn và dùng dấu ngoặc kép cho nội dung tiếng Việt.

## Kiểm tra tài liệu

- Kiểm tra link, anchor, alt text và sự khớp giữa lệnh cài với `codex plugin --help`.
- Chạy `python scripts/cer.py validate` sau khi thêm liên kết. File được README tham chiếu phải có trong `package-files.json` để bản portable vẫn đọc được.
- Chạy unit test và build portable khi sửa đóng gói tài liệu. PNG được giữ nguyên byte trong archive; văn bản vẫn chuẩn hóa newline.
- Cập nhật `CHANGELOG.md` và giữ số liệu nghiệm thu cũ gắn đúng version.

Tài liệu nền tảng được đối chiếu ngày 02-12-2026. Khi nguồn thay đổi, ghi ngày truy cập, phiên bản, lý do thay và kết quả kiểm tra vào báo cáo bảo trì. Các revision chỉ thay sau khi audit nội dung và giấy phép. [OpenAI — Build skills](https://learn.chatgpt.com/docs/build-skills), [OpenAI — Plugins](https://learn.chatgpt.com/docs/plugins).
