#!/usr/bin/env python3
"""Собрать готовую статью файлом .docx; если .docx недоступен — .txt.

    python3 scripts/save_article.py черновик.md -o статья.docx

Читает простой markdown (#, ##, ###, списки, **жирный**, *курсив*, `код`,
горизонтальные линии) и пишет документ Word с нормальными стилями.
"""

import argparse
import re
import sys
from pathlib import Path

INLINE = re.compile(r"(\*\*.+?\*\*|\*[^*\n]+?\*|_[^_\n]+?_|`[^`\n]+?`|\[[^]]+\]\([^)]+\))")
BOLD = re.compile(r"^\*\*(.+)\*\*$", re.S)
LINK = re.compile(r"\[([^]]+)\]\(([^)]+)\)")


def inline_runs(text):
    """Разобрать строку на (текст, bold, italic, mono) для записи в абзац."""
    text = text.strip()
    if re.match(r"^https?://\S+$", text):
        return [(text, False, False, False)]
    runs = []
    for piece in INLINE.split(text):
        if not piece:
            continue
        bold = italic = mono = False
        if piece.startswith("**") and piece.endswith("**") and len(piece) > 4:
            piece, bold = piece[2:-2], True
        elif (piece.startswith("*") and piece.endswith("*")) or (
            piece.startswith("_") and piece.endswith("_")
        ):
            piece, italic = piece[1:-1], True
        elif piece.startswith("`") and piece.endswith("`"):
            piece, mono = piece[1:-1], True
        match = LINK.fullmatch(piece.strip())
        if match:
            label, url = match.group(1), match.group(2)
            piece = label if label == url else f"{label} ({url})"
        runs.append((piece.strip(), bold, italic, mono))
    return runs


def blocks(lines):
    """Разбить текст на блоки: (kind, text)."""
    out = []
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            continue
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", line.strip()):
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            out.append(("h%d" % min(len(heading.group(1)), 3), heading.group(2)))
            continue
        bullet = re.match(r"^[-*+]\s+(.*)$", line.strip())
        if bullet:
            out.append(("bullet", bullet.group(1)))
            continue
        numbered = re.match(r"^\d+[.)]\s+(.*)$", line.strip())
        if numbered:
            out.append(("number", numbered.group(1)))
            continue
        out.append(("para", line))
    return out


def strip_markdown(lines):
    plain = []
    for kind, text in blocks(lines):
        if kind.startswith("h"):
            plain.append("")
            plain.append(LINK.sub(r"\1 (\2)", INLINE.sub(lambda m: m.group(0).strip("*`_"), text)))
            plain.append("")
            continue
        prefix = "• " if kind == "bullet" else ""
        if kind == "number":
            prefix = ""
        text = LINK.sub(lambda m: m.group(1) if m.group(1) == m.group(2) else f"{m.group(1)} ({m.group(2)})", text)
        text = text.replace("**", "").replace("`", "")
        text = re.sub(r"(?<!\w)\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"\1", text)
        plain.append(prefix + text)
    return "\n".join(plain) + "\n"


def write_docx(items, target, title):
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(8)

    first_heading = True
    for kind, text in items:
        if kind.startswith("h"):
            level = int(kind[1])
            if level == 1 and first_heading:
                para = doc.add_heading("", level=0)
                first_heading = False
            else:
                para = doc.add_heading("", level=min(level, 3))
            for piece, bold, italic, mono in inline_runs(text):
                run = para.add_run(piece)
                run.bold = bold
                run.italic = italic
                if mono:
                    run.font.name = "Consolas"
            continue
        style = {"bullet": "List Bullet", "number": "List Number"}.get(kind)
        para = doc.add_paragraph(style=style) if style else doc.add_paragraph()
        for piece, bold, italic, mono in inline_runs(text):
            run = para.add_run(piece)
            run.bold = bold
            run.italic = italic
            if mono:
                run.font.name = "Consolas"

    if title and not doc.paragraphs:
        doc.add_heading(title, level=0)
    doc.save(target)


def main():
    parser = argparse.ArgumentParser(description="Статья на выходе: .docx, иначе .txt")
    parser.add_argument("source", help="черновик статьи (.md или .txt)")
    parser.add_argument("-o", "--output", help="куда писать (по умолчанию рядом с источником)")
    args = parser.parse_args()

    src = Path(args.source)
    lines = src.read_text(encoding="utf-8").splitlines()
    items = blocks(lines)
    title_match = next((t for k, t in items if k.startswith("h")), src.stem)

    target = Path(args.output) if args.output else src.with_suffix(".docx")
    if target.suffix.lower() != ".docx":
        target = target.with_suffix(".docx")

    try:
        write_docx(items, str(target), title_match)
    except ImportError:
        fallback = target.with_suffix(".txt")
        fallback.write_text(strip_markdown(lines), encoding="utf-8")
        print(f"python-docx не установлен — писал .txt: {fallback}")
        print("Для .docx: pip install python-docx (или другой python с этой библиотекой)")
        return 0

    print(f"Готово: {target} ({target.stat().st_size} байт, {len(items)} блоков)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
