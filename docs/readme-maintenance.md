# Bảo trì README và hình minh họa

README ưu tiên đường cài Full và người dùng lần đầu. Hướng dẫn portable có mục riêng. Khi sửa số liệu, lấy mốc release đã nghiệm thu và dẫn báo cáo tương ứng. Phân biệt số skill trong gói, số đủ điều kiện tự chọn, số được Codex khám phá và số ca chạy thật.

## Ảnh catalog

Ảnh `images/catalog-full8.png` được chụp từ catalog render bằng template của repo và inventory Full.8. Dùng Chrome headless, dữ liệu offline và profile tạm riêng. Script kiểm tra catalog trước khi lưu PNG 1440 × 1080 ở khu vực tìm kiếm. Caption trong README giải thích vai trò tra cứu.

Từ repo, tạo trang xem trước trong thư mục build được bỏ qua bởi Git:

```sh
python -c "import sys,json,pathlib; sys.path.insert(0,'scripts'); import full_catalog; p=pathlib.Path('dist/codex-engineering-research-1.1.0-full.8.provenance.json'); r=json.loads(p.read_text(encoding='utf-8')); pathlib.Path('dist/readme-catalog.html').write_bytes(full_catalog.render('codex-engineering-research',r['version'],r['source_inventory']))"
node tests/check_full_catalog_browser.mjs "<chrome-executable>" dist/readme-catalog.html docs/images/catalog-full8.png
```

Truyền đường dẫn Chrome phù hợp máy. Khi version hoặc số skill thay đổi, cập nhật fixture theo inventory mới và xác minh lại tìm kiếm, lọc, sao chép và giao diện hẹp. Xem PNG thực tế trước khi commit. Ảnh chỉ chứa dữ liệu công khai trong catalog.

## Sơ đồ

`images/architecture.svg` là hình vector nguyên bản, dùng màu sáng và chữ có tương phản. Cập nhật theo điểm vào, bộ chọn và đường dẫn resource thực tế trong `full/skills/engineering-research/`. Mô tả title, desc và alt text của README giúp hiểu luồng khi hình không hiển thị.

Mermaid trong README mô tả ba luồng nghiệp vụ. Khi thay node hoặc cạnh, kiểm tra cú pháp, giữ nhãn ngắn và dùng dấu ngoặc kép cho nội dung tiếng Việt.

## Kiểm tra tài liệu

- Kiểm tra link, anchor, alt text và sự khớp giữa lệnh cài với `codex plugin --help`.
- Chạy `python scripts/cer.py validate` sau khi thêm liên kết. File được README tham chiếu phải có trong `package-files.json` để bản portable vẫn đọc được.
- Chạy unit test và build portable khi sửa đóng gói tài liệu. PNG được giữ nguyên byte trong archive; văn bản vẫn chuẩn hóa newline.
- Cập nhật `CHANGELOG.md` và giữ số liệu nghiệm thu cũ gắn đúng version.

Tài liệu nền tảng được đối chiếu ngày 02-12-2026. Khi nguồn thay đổi, ghi ngày truy cập, phiên bản, lý do thay và kết quả kiểm tra vào báo cáo bảo trì. Các revision chỉ thay sau khi audit nội dung và giấy phép. [OpenAI — Build skills](https://learn.chatgpt.com/docs/build-skills), [OpenAI — Plugins](https://learn.chatgpt.com/docs/plugins).
