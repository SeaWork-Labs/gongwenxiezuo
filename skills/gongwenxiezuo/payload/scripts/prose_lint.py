#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公文写作助手 - 语言质检脚本（本地，无外部依赖）。

只提示语言、格式与重复风险，不检查文种要素完整性，不自动改写。
不得把脚本结果作为不加判断的硬性清洗命令。

用法：
  python3 prose_lint.py <草稿文件> [--format] [--structure]
    --format     检查全角/半角标点、引号配对、Markdown 噪点
    --structure  检查重复事项与格式噪点（标题漂移、项目卡片式摘要）
"""
import argparse
import re
import sys


def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def check_punctuation(text):
    issues = []
    half_quotes = len(re.findall(r'[`"\'"]', text))
    if half_quotes:
        issues.append(f"疑似英文半角引号 {half_quotes} 处，公文应使用中文全角引号 “ ” ‘ ’")
    # 全角标点后不应紧跟半角空格导致换行错乱（简单提示）
    if re.search(r"[，。；：、][ \t]", text):
        issues.append("全角标点后存在半角空格，可能影响排版")
    # 引号不配对（粗略：统计中文全角引号数量是否偶数）
    cnt = text.count("“") + text.count("”")
    if cnt % 2 != 0:
        issues.append("中文双引号 “ ” 数量不成对，存在未闭合引号")
    cnt2 = text.count("‘") + text.count("’")
    if cnt2 % 2 != 0:
        issues.append("中文单引号 ‘ ’ 数量不成对，存在未闭合引号")
    return issues


def check_format_noise(text):
    issues = []
    if "**" in text:
        issues.append("正文含 Markdown 加粗 **，正式正文不建议使用")
    if re.search(r"^---+$", text, re.MULTILINE):
        issues.append("正文含 Markdown 横线 ---，正式正文不建议使用")
    if re.search(r"```", text):
        issues.append("正文含 Markdown 代码块，正式正文不建议使用")
    return issues


def check_structure(text):
    issues = []
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    # 标题漂移：连续两个同级标题且无正文
    prev_is_heading = False
    for l in lines:
        is_heading = bool(re.match(r"^#+\s|^\s*一、|^\s*[0-9]+[.、]", l))
        if is_heading and prev_is_heading:
            issues.append(f"连续标题无正文间隔：{l[:20]}...")
        prev_is_heading = is_heading
    # 项目卡片式摘要：大量“一是/二是”且无逻辑层次
    yi_shi = len(re.findall(r"一是|二是|三是|四是|五是", text))
    if yi_shi >= 4:
        issues.append(f"出现 {yi_shi} 处‘一是/二是…’，检查是否机械罗列、缺乏层次")
    # 重复句子（简单 N-gram 重复）
    seen = set()
    for m in re.findall(r".{8,}", text):
        if m in seen:
            issues.append(f"疑似重复表述：{m[:20]}...")
            break
        seen.add(m)
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--format", action="store_true")
    ap.add_argument("--structure", action="store_true")
    args = ap.parse_args()

    text = read_text(args.file)
    all_issues = []

    # 默认做基础标点检查
    all_issues += check_punctuation(text)
    if args.format:
        all_issues += check_format_noise(text)
    if args.structure:
        all_issues += check_structure(text)

    if not all_issues:
        print("未发现明显的语言/格式风险。")
        return 0
    print(f"共发现 {len(all_issues)} 处提示：")
    for i in all_issues:
        print(" - " + i)
    return 0


if __name__ == "__main__":
    sys.exit(main())
