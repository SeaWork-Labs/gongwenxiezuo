#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公文写作助手 - 已有 Word 文档只读审查（本地，无外部接口）。

提取 .docx 的正文文本与基础格式信息，并标记需要用户核验的高风险表述
（精确数字、文号、日期、金额、绝对化表述）。不修改原文件。配合
reference/review_checklist.md 与 reference/fact_discipline.md 使用。

用法：
  python3 review_document.py <文件.docx> [--verify]
    --verify  额外输出“待用户核验”高风险表述清单
"""
import argparse
import os
import re
import sys

try:
    from docx import Document
    HAVE_DOCX = True
except Exception:
    HAVE_DOCX = False

# 高风险模式：文号、日期、金额、百分比、排名/唯一/领先、精确数字连写
PATTERNS = {
    "发文字号": re.compile(r"[一-龥]{2,8}〔\d{4}〕\d+号"),
    "日期": re.compile(r"\d{4}年\d{1,2}月\d{1,2}日"),
    "金额": re.compile(r"\d+(\.\d+)?\s*(万元|亿元|元|万|亿)"),
    "百分比": re.compile(r"\d+(\.\d+)?%"),
    "绝对化": re.compile(r"(全国首个|全省首个|唯一|领先|最大|首次)"),
    "精确数字": re.compile(r"\d{4,}\s*(个|项|家|人|件|吨|公里|平方米)"),
}


def extract_text(path):
    doc = Document(path)
    paras = [p.text for p in doc.paragraphs]
    tables = []
    for t in doc.tables:
        rows = []
        for row in t.rows:
            rows.append([c.text for c in row.cells])
        tables.append(rows)
    return paras, tables


def main():
    if not HAVE_DOCX:
        print("[错误] 未检测到 python-docx，无法读取 Word。请先安装：python3 -m pip install python-docx",
              file=sys.stderr)
        return 2
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.file):
        print(f"[错误] 文件不存在：{args.file}", file=sys.stderr)
        return 1

    paras, tables = extract_text(args.file)
    full = "\n".join(paras)
    for t in tables:
        for row in t:
            full += "\n" + " | ".join(row)

    print(f"段落数：{len(paras)}，表格数：{len(tables)}")
    print("-" * 40)
    print("正文预览（前 800 字）：")
    print(full[:800])

    if args.verify:
        print("-" * 40)
        print("待用户核验的高风险表述：")
        found = False
        for name, pat in PATTERNS.items():
            for m in pat.findall(full):
                token = m if isinstance(m, str) else "".join(m)
                print(f"  [{name}] {token}")
                found = True
        if not found:
            print("  （未检出明显高风险数字/文号/绝对化表述）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
