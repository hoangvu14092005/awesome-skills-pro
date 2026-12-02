"""Build an offline catalog from the skills actually packaged for Codex."""
import json
import re
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "docs" / "full-catalog.html"
GROUPS = {
    "engineering": "Engineering",
    "research": "Research",
    "ml": "AI / ML",
    "tools": "Tools & Services",
}
TASKS = {
    "matt-domain-modeling": ("engineering", "Làm rõ yêu cầu", "Chốt từ vựng, quy tắc nghiệp vụ và phạm vi."),
    "superpowers-systematic-debugging": ("engineering", "Tìm nguyên nhân lỗi", "Tái hiện lỗi và khoanh vùng trước khi sửa."),
    "superpowers-test-driven-development": ("engineering", "Sửa lỗi có kiểm thử", "Viết test tái hiện, sửa rồi chạy lại."),
    "addy-code-review-and-quality": ("engineering", "Review code", "Rà tính đúng, khả năng bảo trì và rủi ro."),
    "graphify-graphify": ("engineering", "Đọc kiến trúc codebase", "Dựng hoặc truy vấn đồ thị và kiểm tra mã gốc."),
    "planning-planning-with-files": ("engineering", "Lập kế hoạch nhiều bước", "Giữ kế hoạch, phát hiện và tiến độ trong dự án."),
    "last30days-last30days": ("research", "Tìm thông tin gần đây", "Tìm tín hiệu cộng đồng trong cửa sổ 30 ngày."),
    "ars-academic-research-suite": ("research", "Tổng quan tài liệu và trích dẫn", "Sàng lọc công trình và xem lại bằng chứng học thuật."),
    "orchestra-brainstorming-research-ideas": ("research", "Tìm câu hỏi nghiên cứu", "Tạo và sàng lọc các hướng có thể kiểm tra."),
    "orchestra-ml-paper-writing": ("research", "Viết bài báo AI/ML", "Tổ chức phương pháp, kết quả và giới hạn."),
    "orchestra-lm-evaluation-harness": ("ml", "Đánh giá mô hình ngôn ngữ", "Chọn bộ test, tiêu chí và phép so sánh có thể chạy lại."),
    "ecc-eval-harness": ("ml", "Thiết kế và ghi nhận đánh giá", "Lập ca đánh giá, lưu biên nhận và kiểm tra bằng chứng."),
    "openai-plugin-creator": ("tools", "Tạo plugin Codex", "Tạo cấu trúc plugin và khai báo nơi cài."),
}


def group_for(source, name):
    if name in TASKS:
        return TASKS[name][0]
    if source == "orchestra":
        return "ml"
    if source in ("ars", "last30days"):
        return "research"
    if source == "openai":
        return "tools"
    stem = name.removeprefix(f"{source}-")
    if re.search(r"(^|-)research(-|$)|(^|-)literature(-|$)", stem):
        return "research"
    return "engineering"


def render(identity, version, sources):
    inventory = [
        {"id": item["name"], "group": item["group"], "description": item["description"], "source": source["id"]}
        for source in sources for item in source["skills"]
    ]
    by_id = {row["id"]: row for row in inventory}
    missing = TASKS.keys() - by_id.keys()
    if missing:
        raise ValueError(f"recommended skills absent from bundle: {sorted(missing)}")
    if len(by_id) != len(inventory):
        raise ValueError("duplicate skills in catalog")
    tasks = [{"id": key, "title": title, "note": note}
             for key, (_, title, note) in TASKS.items()]
    payload = {
        "plugin": identity, "version": version, "groups": GROUPS,
        "sources": {source["id"]: source["repository"].removeprefix("https://github.com/") for source in sources},
        "skills": sorted(inventory, key=lambda row: row["id"]), "tasks": tasks,
    }
    # Upstream text is displayed as text, and cannot close the JSON script element.
    safe = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count("__CER_CATALOG_DATA__") != 1:
        raise ValueError("catalog data marker missing or repeated")
    return template.replace("__CER_CATALOG_DATA__", safe).encode("utf-8")
