#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公文写作助手 - 本地 Word 排版脚本（仅依赖 python-docx，无外部接口）。

读取临时正文文件（.txt / .md，使用 output_guide.md 规定的 Markdown 格式），
生成普通格式 .docx。多行正文不得通过命令行 --text 传入，应先写入文件。

用法：
  python3 format_document.py official-docs/input/official_doc_content.txt [--output 文件名.docx]

特性：
  - 标题层级：# -> 一级标题，## -> 二级，### -> 三级
  - 普通段落、有序/无序列表、Markdown 表格（含 <!-- landscape-table --> 横向提示）
  - 公文常用字体：标题用黑体/方正小标宋，正文用仿宋_GB2312（打开端缺字体时由 Word/WPS 替换）
  - 国标版面（GB/T 9704-2012）：A4、页边距上37/下35/左28/右26mm（版心156×225mm）、
    正文3号仿宋、行距固定值28磅、正文首行缩进2字符、页码“— N —”居中页脚
  - “附件：”开头的说明行自动不缩进，置于落款之前
  - 文末固定保留： 【AI生成提示】内容由AI生成，内容仅供参考。
  - 红头文件生成由 template_generator.py 完成，本脚本不处理版头/版记红头元素
"""
import argparse
import json
import os
import re
import sys

try:
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    HAVE_DOCX = True
except Exception:
    HAVE_DOCX = False

# 允许从同目录导入国标版面模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from gb_layout import (
        apply_normal_style, set_page_setup, add_page_number, set_para_layout,
        set_run_font as gb_set_run_font, BODY_SIZE_PT,
    )
    HAVE_GB = True
except Exception:
    HAVE_GB = False

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(SKILL_DIR, "config", "format.json")
DEFAULT_OUTPUT_DIR = os.path.join(SKILL_DIR, "official-docs", "output")
AI_HINT = "【AI生成提示】内容由AI生成，内容仅供参考。"

BODY_FONT = "仿宋_GB2312"
HEADING_FONT = "黑体"
TITLE_FONT = "方正小标宋简体"


def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"output": {"dir": DEFAULT_OUTPUT_DIR}}


def set_run_font(run, font_name, size=None):
    run.font.name = font_name
    if size:
        run.font.size = Pt(size)
    # 同时设置东亚字体
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), font_name)
    rfonts.set(qn("w:ascii"), font_name)
    rfonts.set(qn("w:hAnsi"), font_name)


def parse_title_from_text(first_line):
    return first_line.lstrip("#").strip() if first_line.startswith("#") else first_line.strip()


def build_document(text):
    doc = Document()
    # 默认正文样式字体与行距（国标：3 号仿宋，行距固定值 28 磅）
    if HAVE_GB:
        apply_normal_style(doc)
    else:
        style = doc.styles["Normal"]
        style.font.name = BODY_FONT
        style.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    lines = text.splitlines()
    i = 0
    n = len(lines)
    title_set = False
    pending_landscape = False

    while i < n:
        line = lines[i].rstrip("\n")
        stripped = line.strip()

        # 横向表格标记
        if stripped == "<!-- landscape-table -->":
            pending_landscape = True
            i += 1
            continue

        # 标题
        m = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            content = m.group(2).strip()
            if not title_set and level == 1:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(content)
                set_run_font(r, TITLE_FONT, 22)
                if HAVE_GB:
                    set_para_layout(p, 0)
                title_set = True
            else:
                p = doc.add_paragraph()
                r = p.add_run(content)
                set_run_font(r, HEADING_FONT, 16 if level == 1 else (14 if level == 2 else 12))
                if HAVE_GB:
                    set_para_layout(p, 0)
            i += 1
            continue

        # 表格
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]):
            table_lines = []
            while i < n and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            rows = []
            for idx, tl in enumerate(table_lines):
                if idx == 1:  # 分隔行
                    continue
                cells = [c.strip() for c in tl.strip().strip("|").split("|")]
                rows.append(cells)
            if rows:
                t = doc.add_table(rows=len(rows), cols=len(rows[0]))
                t.style = "Table Grid"
                for ri, row in enumerate(rows):
                    for ci, val in enumerate(row):
                        cell = t.cell(ri, ci)
                        cell.text = ""
                        cr = cell.paragraphs[0].add_run(val)
                        set_run_font(cr, BODY_FONT, 10.5)
                # 横向页面提示仅作占位说明（实际横向由 Word 分节实现，此处简化）
                if pending_landscape:
                    pending_landscape = False
            continue

        # 列表
        lm = re.match(r"^(\s*)([-*]|\d+[.、])\s+(.*)$", stripped)
        if lm:
            content = lm.group(3).strip()
            p = doc.add_paragraph(style="List Bullet" if lm.group(2) in ("-", "*") else "List Number")
            r = p.add_run(content)
            set_run_font(r, BODY_FONT, BODY_SIZE_PT if HAVE_GB else 12)
            if HAVE_GB:
                set_para_layout(p, 0)
            i += 1
            continue

        # 空行
        if stripped == "":
            i += 1
            continue

        # 普通段落（含“附件：”说明行，不缩进）
        is_attachment = stripped.startswith("附件：") or stripped.startswith("附件:")
        p = doc.add_paragraph()
        r = p.add_run(stripped)
        set_run_font(r, BODY_FONT, BODY_SIZE_PT if HAVE_GB else 12)
        if HAVE_GB:
            set_para_layout(p, 0 if is_attachment else 2)
        i += 1

    # 固定 AI 提示
    hint_p = doc.add_paragraph()
    hr = hint_p.add_run(AI_HINT)
    set_run_font(hr, BODY_FONT, 9)
    return doc


def next_output_path(out_dir, base_name):
    base = base_name
    path = os.path.join(out_dir, base)
    if not os.path.exists(path):
        return path
    v = 1
    while True:
        cand = os.path.join(out_dir, f"{os.path.splitext(base)[0]}_v{v}.docx")
        if not os.path.exists(cand):
            return cand
        v += 1


def main():
    if not HAVE_DOCX:
        print("[错误] 未检测到 python-docx，无法生成 Word。请先安装：python3 -m pip install python-docx",
              file=sys.stderr)
        return 2
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--output", help="输出 .docx 路径或文件名")
    args = ap.parse_args()

    if not os.path.exists(args.input):
        print(f"[错误] 输入文件不存在：{args.input}", file=sys.stderr)
        return 1

    with open(args.input, "r", encoding="utf-8") as f:
        text = f.read()

    doc = build_document(text)

    if HAVE_GB:
        set_page_setup(doc)
        add_page_number(doc)

    cfg = load_config()

    if args.output and not os.path.isdir(args.output):
        # 显式指定输出文件路径：确保父目录存在
        out_path = args.output if args.output.endswith(".docx") else args.output + ".docx"
        parent = os.path.dirname(out_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
    else:
        out_dir = args.output if args.output else cfg.get("output", {}).get("dir", DEFAULT_OUTPUT_DIR)
        os.makedirs(out_dir, exist_ok=True)
        first_line = (text.splitlines()[0] if text.splitlines() else "公文")
        title = parse_title_from_text(first_line)
        safe = re.sub(r"[\\/:*?\"<>|]", "_", title)[:40] or "公文"
        out_path = next_output_path(out_dir, safe + ".docx")

    doc.save(out_path)
    print(out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
