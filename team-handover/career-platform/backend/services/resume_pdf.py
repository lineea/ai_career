"""简历 HTML 模板 + WeasyPrint 渲染（批量导出用）

模板只用 block / float / inline-block，禁用 flex / grid，保证浏览器打印与 WeasyPrint 版式一致。
"""
import html
from typing import Any, Dict, List, Tuple

RESUME_CSS = """
@page { size: A4; margin: 12mm 14mm; }
* { box-sizing: border-box; }
body {
  font-family: "Noto Sans CJK SC", "Noto Sans SC", "Source Han Sans SC", sans-serif;
  color: #1b1a17; font-size: 10.5pt; line-height: 1.5; margin: 0;
}
.head { border-bottom: 1px solid #c9c4ba; padding-bottom: 8px; margin-bottom: 10px; }
.name { font-size: 20pt; font-weight: 700; letter-spacing: 1px; }
.contact { font-size: 9.5pt; color: #55514b; margin-top: 4px; }
.contact span { margin-right: 14px; }
.sec { margin-bottom: 9px; break-inside: avoid; }
.sec-title { font-size: 11pt; font-weight: 700; color: #a33c26; margin-bottom: 4px; }
.text { font-size: 10.5pt; }
.tags span { display: inline-block; border: 1px solid #d8d3c8; padding: 1px 7px; margin: 0 6px 4px 0; font-size: 9.5pt; }
.item { margin-bottom: 6px; break-inside: avoid; }
.row { overflow: hidden; }
.left { float: left; font-weight: 700; }
.right { float: right; color: #6b6660; font-size: 9.5pt; }
.role { font-size: 9.5pt; color: #55514b; margin-top: 1px; clear: both; }
ul { margin: 3px 0 0 0; padding-left: 16px; }
li { margin-bottom: 2px; }
"""


def _e(v: Any) -> str:
    return html.escape(str(v or ""))


def build_resume_html(content: Dict[str, Any], profile: Dict[str, Any], job_title: str = "") -> str:
    contact = []
    if profile.get("major"):
        contact.append(_e(profile["major"]))
    if profile.get("grade"):
        contact.append(f"{_e(profile['grade'])} 年级")
    if job_title:
        contact.append("求职意向：" + _e(job_title))

    parts: List[str] = [
        "<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>",
        f"<style>{RESUME_CSS}</style></head><body>",
        "<div class='head'>",
        f"<div class='name'>{_e(profile.get('name') or '姓名')}</div>",
        "<div class='contact'>" + "".join(f"<span>{c}</span>" for c in contact) + "</div>",
        "</div>",
    ]

    summary = (content.get("summary") or "").strip()
    if summary:
        parts.append(f"<div class='sec'><div class='sec-title'>个人简介</div><div class='text'>{_e(summary)}</div></div>")

    skills = content.get("skills") or []
    if skills:
        tags = "".join(f"<span>{_e(s.get('name'))}</span>" for s in skills)
        parts.append(f"<div class='sec'><div class='sec-title'>专业技能</div><div class='tags'>{tags}</div></div>")

    exps = content.get("experiences") or []
    if exps:
        parts.append("<div class='sec'><div class='sec-title'>项目与实习经历</div>")
        for e in exps:
            bullets = [b for b in (e.get("bullets") or []) if str(b).strip()]
            parts.append("<div class='item'>")
            parts.append(f"<div class='row'><span class='left'>{_e(e.get('title'))}</span><span class='right'>{_e(e.get('period'))}</span></div>")
            if e.get("role"):
                parts.append(f"<div class='role'>{_e(e['role'])}</div>")
            if bullets:
                parts.append("<ul>" + "".join(f"<li>{_e(b)}</li>" for b in bullets) + "</ul>")
            parts.append("</div>")
        parts.append("</div>")

    parts.append("</body></html>")
    return "".join(parts)


def render_pdf(html_str: str) -> Tuple[bytes, int]:
    """渲染 HTML 为 PDF，返回 (字节, 页数)。WeasyPrint 延迟导入，避免常驻内存。"""
    from weasyprint import HTML

    doc = HTML(string=html_str).render()
    return doc.write_pdf(), len(doc.pages)
