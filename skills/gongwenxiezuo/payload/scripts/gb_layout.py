#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公文写作助手 - 本地 GB/T 9704-2012 版面排版模块（仅依赖 python-docx，无外部接口）。

提供纯本地的国标版面能力，全部按《党政机关公文格式》(GB/T 9704-2012) 常用参数实现：
  - 纸张 A4（210mm × 297mm）
  - 页边距：上 37mm、下 35mm、左 28mm、右 26mm（由此自然形成 156mm × 225mm 版心）
  - 正文：3 号仿宋（16pt），行距固定值 28 磅
  - 首行缩进：2 字符（仅正文段落，标题/小标题/列表/版记不缩进）
  - 页码：版心下边缘之下，阿拉伯数字左右各一条一字线，格式 “— 1 —”，居中
  - 密级（紧急程度）顶格、签发人（上行文右空一字）、附件说明、抄送栏辅助函数

本模块不生成 PDF，不调用任何网络或外部服务。
"""
import os

from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ---- 国标常量 ----
PAGE_W_MM = 210
PAGE_H_MM = 297
MARGIN_TOP_MM = 37
MARGIN_BOTTOM_MM = 35
MARGIN_LEFT_MM = 28
MARGIN_RIGHT_MM = 26
BODY_FONT = "仿宋_GB2312"
BODY_SIZE_PT = 16          # 3 号字
LINE_SPACING_PT = 28       # 固定值 28 磅
RED = RGBColor(0xC0, 0x00, 0x00)


def set_run_font(run, font_name, size=None, color=None, bold=False):
    """设置 run 的东亚/西文字体、字号、颜色、加粗。"""
    run.font.name = font_name
    run.font.bold = bold
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), font_name)
    rfonts.set(qn("w:ascii"), font_name)
    rfonts.set(qn("w:hAnsi"), font_name)


def set_page_setup(doc):
    """套用 A4 与国标页边距，自动形成 156×225mm 版心。"""
    sec = doc.sections[0]
    sec.page_width = Mm(PAGE_W_MM)
    sec.page_height = Mm(PAGE_H_MM)
    sec.top_margin = Mm(MARGIN_TOP_MM)
    sec.bottom_margin = Mm(MARGIN_BOTTOM_MM)
    sec.left_margin = Mm(MARGIN_LEFT_MM)
    sec.right_margin = Mm(MARGIN_RIGHT_MM)


def set_para_layout(p, indent_chars=0, size=BODY_SIZE_PT):
    """设置段落行距（固定值 28 磅）与可选首行缩进（按字号×字符数）。"""
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(LINE_SPACING_PT)
    if indent_chars:
        pf.first_line_indent = Pt(size * indent_chars)


def _add_page_field(paragraph):
    """在段落末尾插入 PAGE 域（阿拉伯数字页码）。"""
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def add_page_number(doc):
    """在页脚居中插入 “— 1 —” 格式页码（4 号宋体）；已存在则跳过。"""
    sec = doc.sections[0]
    footer = sec.footer
    footer.is_linked_to_previous = False
    # 已存在页码内容则跳过（避免重复添加）
    if footer.paragraphs and (footer.paragraphs[0].text.strip() or footer.paragraphs[0].runs):
        for p in footer.paragraphs:
            xml = p._p.xml
            if "PAGE" in xml:
                return
    p = footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("— ")
    set_run_font(r1, "宋体", 14)
    _add_page_field(p)
    r2 = p.add_run(" —")
    set_run_font(r2, "宋体", 14)


def apply_normal_style(doc):
    """设置 Normal 样式默认字体（3 号仿宋）与行距。"""
    style = doc.styles["Normal"]
    style.font.name = BODY_FONT
    style.font.size = Pt(BODY_SIZE_PT)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(LINE_SPACING_PT)


def build_secret_line(doc, secret):
    """密级（紧急程度）顶格编排在版心左上角，3 号黑体。返回段落。"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_para_layout(p, indent_chars=0)
    r = p.add_run(secret)
    set_run_font(r, "黑体", BODY_SIZE_PT)
    return p


def build_signer_line(doc, doc_number, signer):
    """
    上行文版头发文字号行：发文字号左空一字、签发人右空一字，同行。
    非上行文（无签发人）时仅居中排发文字号。返回段落。
    """
    p = doc.add_paragraph()
    set_para_layout(p, indent_chars=0)
    if signer:
        # 右对齐制表位，位置约在版心右边缘（156mm）
        p.paragraph_format.tab_stops.add_tab_stop(
            Mm(MARGIN_LEFT_MM + 156), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.SPACES
        )
        rL = p.add_run(doc_number)
        set_run_font(rL, BODY_FONT, BODY_SIZE_PT)
        p.add_run("\t")
        rR = p.add_run("签发人：" + signer)
        set_run_font(rR, BODY_FONT, BODY_SIZE_PT)
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(doc_number)
        set_run_font(r, BODY_FONT, BODY_SIZE_PT)
    return p


def build_redtail(doc, org, copy_to=None):
    """版记：红色分隔线 + 抄送栏（可选）+ 印发说明，4 号仿宋。返回末尾段落。"""
    # 红色分隔线
    p_sep = doc.add_paragraph()
    pPr = p_sep._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "C00000")
    pbdr.append(bottom)
    pPr.append(pbdr)

    if copy_to:
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.LEFT
        set_para_layout(pc, indent_chars=0)
        r = pc.add_run("抄送：" + copy_to)
        set_run_font(r, BODY_FONT, 14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para_layout(p, indent_chars=0)
    r = p.add_run("（此件发至 XX，由%s印发）" % org)
    set_run_font(r, BODY_FONT, 14)
    return doc


def insert_blocks_at_front(doc, blocks):
    """将若干段落（按书写顺序）整体移动到文档最前面。"""
    body = doc.element.body
    for p in reversed(blocks):
        body.insert(0, p._p)


if __name__ == "__main__":
    # 简单自检：生成一个带国标版面的空文档用于验证
    d = Document()
    apply_normal_style(d)
    set_page_setup(d)
    add_page_number(d)
    d.add_paragraph("示例正文，用于验证国标版面参数。")
    set_para_layout(d.paragraphs[-1], indent_chars=2)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "official-docs", "output", "_gb_layout_selfcheck.docx")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    d.save(out)
    print("self-check saved:", os.path.abspath(out))
