# Bảo trì README và hình minh họa

README tiếng Anh mặc định ưu tiên đường cài Full và người dùng lần đầu. Hướng dẫn portable có mục riêng. Khi sửa số liệu, lấy mốc release đã nghiệm thu và dẫn báo cáo tương ứng. Phân biệt số skill trong gói, số đủ điều kiện tự chọn, số được Codex khám phá và số ca chạy thật.

## Ảnh bìa

Ảnh `images/engineering-research-hero.png` được tạo bằng công cụ ImageGen tích hợp ngày 03-12-2026. Đây là minh họa nhận diện repo Awesome Skills Pro, sản phẩm Codex Engineering Research. Hình đặt dưới tiêu đề README, mô tả các chuyên môn đi vào một plugin Codex và ba đầu ra Engineering, Research, Verification.

Khi đổi banner, giữ tên repo rõ, kiểm tra chữ ở kích thước README và chỉ dùng số liệu đã xác minh. “11 sources” là mốc của Full.8; cần kiểm tra lại nếu thêm nguồn. Thay file trong workspace, cập nhật alt text, allowlist và ca kiểm tra PNG. Ảnh catalog cũ đã được loại khỏi README và gói tài liệu.

Prompt cuối dùng cho ảnh bìa:

> Create one polished wide GitHub README hero banner specifically for the repository 'awesome-skills-pro', whose product is Codex Engineering Research. Panoramic 2.5:1 composition. The banner must make the repository's actual purpose immediately clear. Prominent crisp, perfectly legible typography integrated into the design, exact text: large heading 'AWESOME SKILLS PRO'; immediately below, 'Engineering + Research for Codex'; small supporting text 'ONE PLUGIN · 11 SOURCES'. Place the title in the upper-left with generous space and clear hierarchy. The illustration below and to the right is an elegant isometric software workbench: a central jade-glass plugin module clearly labeled 'CODEX', connected to a small source-code editor displaying a few abstract code lines, a stack of research papers with citation markers and a magnifying lens, and a verification panel with simple checkmarks. Three visually clear small labels identify these capabilities: 'ENGINEERING', 'RESEARCH', 'VERIFICATION'. A few organized modular skill tiles converge into the central plugin, communicating specialist methods selected for each task. Sophisticated editorial 3D rendering with tactile ivory paper, deep forest-green technical surfaces, translucent jade glass, restrained warm-metal accents, soft studio shadows and a clean warm off-white background. Balance meaningful software and research imagery with uncluttered composition. Every element should support the identity of a Codex plugin that combines engineering and evidence-based research. No bridge, no generic landscape, no robots, no humanoid brain, no invented benchmark numbers, no extra slogans, no company logos, no watermark. Keep all text and significant elements comfortably inside the canvas margins. The image should remain clear when displayed 900 pixels wide in a GitHub README.

## Sơ đồ kiến trúc

`images/architecture.png` được tạo bằng ImageGen tích hợp ngày 05-12-2026, thay bản SVG trong README. Nhãn dùng tiếng Anh, gồm năm bước request → coordinator → offline selector → load a method → execute and verify. Library chứa 11 nguồn được ghim và ba work mode là thành phần của coordinator. Kết quả thuộc workspace dự án.

Khi cập nhật, đối chiếu routing và kiểm tra checksum với implementation ở `full/skills/engineering-research/`. Kiểm tra hướng mũi tên, chữ, giới hạn canvas và khả năng đọc ở chiều rộng README. Giữ alt text mô tả quy trình cho cả hai ngôn ngữ. Nội dung sơ đồ là luồng khái niệm của bản Full.8; số nguồn phải cập nhật nếu thành phần nhập thay đổi.

<details>
<summary>Architecture image — generation prompt</summary>

Create an accurate, premium software architecture infographic for the GitHub repository AWESOME SKILLS PRO, product Codex Engineering Research. Landscape 16:10 canvas, very high resolution, large perfectly legible English typography. Refined ivory background, dark forest-green typography, emerald accents, understated dimensional glass and brushed-metal details matching the project's editorial 3D identity. Diagram-first clarity, substantial whitespace, straight organized arrows, no crossing lines, no decorative clutter. Exact main title "HOW AWESOME SKILLS PRO WORKS". Subtitle "One Codex plugin. Specialist methods selected for each task."

Use the following exact content and topology. Main flow across the upper half is five neatly aligned numbered cards linked left to right by arrowheads:
1 "YOUR REQUEST" with lines "Describe the outcome" and "Goal · Scope · Acceptance criteria"
2 "CODEX COORDINATOR" with lines "engineering-research" and "Choose mode and stage"
3 "OFFLINE SELECTOR" with lines "Stage · Domain · Authorization" and "Up to 3 candidates"
4 "LOAD A METHOD" with lines "Verify SHA-256" and "Read only what is needed"
5 "EXECUTE & VERIFY" with lines "Use Codex tools" and "Run relevant checks"

Below the main flow, directly beneath cards 3 and 4, place an elegant knowledge-library panel titled "PINNED KNOWLEDGE LIBRARY", with lines "11 source repositories" and "Skills · Scripts · References". Show a short clearly labeled arrow from OFFLINE SELECTOR into this library labeled "Find", and a separate short arrow from the library up into LOAD A METHOD labeled "Read". Keep these arrows distinct and avoid crossing the main flow.

Below cards 1 and 2 place a compact panel titled "WORK MODES", with three neat lines "Engineering", "Research", "Research → Engineering". A subtle short connecting line to CODEX COORDINATOR shows these are its modes, not separate agents.

Along the bottom span a deep forest-green project-workspace panel titled "RESULTS IN YOUR PROJECT WORKSPACE", with four clearly separated deliverables "Code & Tests", "Sources & Citations", "Design Decisions", "Verification Report". Connect EXECUTE & VERIFY down along the outer right edge into this results panel.

A small readable footer under the library says "Session permissions and task scope apply throughout."
Do not show actual upstream names or provider logos, invented statistics, test-pass rates, or any new runtime. This is a single plugin using the Codex host. Keep all content comfortably within the margins. Avoid paragraph text and microscopic labels. Crisp professional information design with enough material depth to look designed, while the arrows, hierarchy and exact English labels remain immediately understandable at README width.

</details>

## Kiểm tra tài liệu

- Kiểm tra link, anchor, alt text và sự khớp giữa lệnh cài với `codex plugin --help`.
- Chạy `python scripts/cer.py validate` sau khi thêm liên kết. File được README tham chiếu phải có trong `package-files.json` để bản portable vẫn đọc được.
- Chạy unit test và build portable khi sửa đóng gói tài liệu. PNG được giữ nguyên byte trong archive; văn bản vẫn chuẩn hóa newline.
- Cập nhật `CHANGELOG.md` và giữ số liệu nghiệm thu cũ gắn đúng version.

Tài liệu nền tảng được đối chiếu ngày 02-12-2026. Khi nguồn thay đổi, ghi ngày truy cập, phiên bản, lý do thay và kết quả kiểm tra vào báo cáo bảo trì. Các revision chỉ thay sau khi audit nội dung và giấy phép. [OpenAI — Build skills](https://learn.chatgpt.com/docs/build-skills), [OpenAI — Plugins](https://learn.chatgpt.com/docs/plugins).


## Cơ sở biên tập ngày 05-12-2026

Đối chiếu trực tiếp README hiện hành của bốn repo. Đây là nhận xét về bố cục; chưa có đo lường tác động đến người đọc.

| Repo tham khảo | Cách họ trình bày | Áp dụng vào README của CER |
|---|---|---|
| uv | Một câu định vị, highlights, cài đặt rồi ví dụ theo chức năng | Mở bằng mục đích sản phẩm và lợi ích có thể hiểu ngay |
| Ollama | Lời giới thiệu ngắn, đường tải/cài theo môi trường và lệnh bắt đầu | Giữ một đường cài Full rõ ràng và một việc đầu tiên có thể thử |
| Superpowers | Giải thích trải nghiệm làm việc trước, workflow và thư viện skill sau | Dùng yêu cầu tự nhiên cùng đầu ra kỳ vọng trước phần bộ chọn |
| MarkItDown | Nêu công việc cụ thể, phạm vi hỗ trợ, cài và dùng, rồi dependency tùy chọn | Mô tả đầu ra và tài nguyên cần cho tác vụ ngay tại ngữ cảnh |

Bản cũ đưa số lượng skill, báo cáo nghiệm thu, hai sơ đồ và quy trình nội bộ vào cùng một trang dài. Bản biên tập lấy ba ví dụ làm trục chính, giữ một sơ đồ kiến trúc, đưa số liệu sau cách dùng và thu gọn portable trong mục mở rộng. Giữ ảnh bìa nhận diện Awesome Skills Pro theo yêu cầu của chủ repo. Ngôn ngữ chính vẫn là tiếng Việt. Các lệnh cài và số liệu giữ theo phiên bản đã nghiệm thu.

Nguồn đã đọc:
- [uv README](https://github.com/astral-sh/uv/blob/main/README.md)
- [Ollama README](https://github.com/ollama/ollama/blob/main/README.md)
- [Superpowers README](https://github.com/obra/superpowers/blob/main/README.md)
- [MarkItDown README](https://github.com/microsoft/markitdown/blob/main/README.md)

## Hai ngôn ngữ

`README.md` là bản tiếng Anh mặc định; `README.vi.md` là bản tiếng Việt. Giữ link chuyển đổi đầu file, anchor, lệnh cài, version, số liệu và giới hạn kiểm chứng đồng bộ. Khi đổi hướng dẫn, sửa cả hai bản. Hình bìa và sơ đồ kiến trúc nhãn tiếng Anh dùng chung cho hai bản. Các tài liệu dẫn tới có thể dùng tiếng Việt.
