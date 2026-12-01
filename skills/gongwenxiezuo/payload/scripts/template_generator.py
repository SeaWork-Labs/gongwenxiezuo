#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公文写作助手 - 本地红头文件生成脚本（仅依赖 python-docx，无外部接口）。

仅当用户明确要求“红头文件 / 红头版 / 套红头 / 生成红头”时调用。
先生成普通 Word，再调用本脚本生成红头版本：插入版头（发文机关标志、发文字号、
红色分隔线，上行文另附签发人）、版记（含可选抄送栏），并移除普通 Word 中已有的
AI 提示语，以符合国标版记排版。同时套用 GB/T 9704-2012 页面与页码版面。

用法：
  python3 template_generator.py <文种> --input 普通Word路径 --org "发文机关" --doc-number "发文字号"
      [--secret "秘密★1年"] [--signer "张三"] [--copy-to "XX单位，XX单位"]

<文种> 仅用于决定版记默认知晓范围措辞，如：通知、通报、报告、函 等。
"""
import argparse
import os
import re
import sys

try:
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    HAVE_DOCX = True
except Exception:
    HAVE_DOCX = False

# 允许从同目录导入国标版面模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from gb_layout import (
        build_secret_line, build_signer_line, build_redtail,
        insert_blocks_at_front, set_page_setup, add_page_number,
        RED, BODY_SIZE_PT,
    )
    HAVE_GB = True
except Exception:
    HAVE_GB = False

AI_HINT = "【AI生成提示】内容由AI生成，内容仅供参考。"
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def set_run_font(run, font_name, size=None, color=None, bold=False):
    run.font.name = font_name
    run.font.bold = bold
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), font_name)
    rfonts.set(qn("w:ascii"), font_name)
    rfonts.set(qn("w:hAnsi"), font_name)


def add_red_separator(doc):
    """在文档中插入一条红色水平分隔线（用底部边框段落模拟）。"""
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "C00000")
    pbdr.append(bottom)
    pPr.append(pbdr)
    return p


def build_redhead(doc, org, doc_number, genre, secret=None, signer=None):
    # 先创建各版头段落（追加到末尾），再整体移动到文档最前
    blocks = []

    # 密级（紧急程度）：顶格，3 号黑体，置于版心左上角
    if secret:
        blocks.append(build_secret_line(doc, secret))

    # 版头：发文机关标志（红色、居中、小标宋）
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p1.add_run(org)
    set_run_font(r1, "方正小标宋简体", 28, color=RED, bold=True)
    blocks.append(p1)

    # 机关标志下空二行，再排发文字号（上行文附签发人）
    for _ in range(2):
        blocks.append(doc.add_paragraph())
    blocks.append(build_signer_line(doc, doc_number, signer))

    # 红色分隔线
    blocks.append(add_red_separator(doc))

    # 整体置顶
    insert_blocks_at_front(doc, blocks)
    return doc


def remove_ai_hint(doc):
    for p in list(doc.paragraphs):
        if AI_HINT in p.text:
            for run in p.runs:
                run.text = ""
    return doc


def main():
    if not HAVE_DOCX:
        print("[错误] 未检测到 python-docx，无法生成红头文件。请先安装：python3 -m pip install python-docx",
              file=sys.stderr)
        return 2
    ap = argparse.ArgumentParser()
    ap.add_argument("genre", help="文种，如 通知/通报/报告/函")
    ap.add_argument("--input", required=True)
    ap.add_argument("--org", required=True)
    ap.add_argument("--doc-number", required=True)
    ap.add_argument("--secret", help="密级/紧急程度，如 “秘密★1年”")
    ap.add_argument("--signer", help="签发人（上行文：报告、请示等）")
    ap.add_argument("--copy-to", help="抄送机关，逗号分隔，如 “XX单位，XX单位”")
    ap.add_argument("--output")
    args = ap.parse_args()

    if not os.path.exists(args.input):
        print(f"[错误] 输入文件不存在：{args.input}", file=sys.stderr)
        return 1

    doc = Document(args.input)
    doc = remove_ai_hint(doc)

    # 套用国标页面与页码版面（输入若非本技能生成也可补齐）
    if HAVE_GB:
        set_page_setup(doc)
        add_page_number(doc)

    doc = build_redhead(doc, args.org, args.doc_number, args.genre,
                        secret=args.secret, signer=args.signer)
    doc = build_redtail(doc, args.org, copy_to=args.copy_to)

    out = args.output or (os.path.splitext(args.input)[0] + "_red.docx")
    if not out.endswith(".docx"):
        out += ".docx"
    doc.save(out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
