# -*- coding: utf-8 -*-
"""重复清理：检查同一事实多节重复、标题漂移、项目卡片式摘要。"""
import re


def check(text):
    issues = []
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    seen = {}
    for l in lines:
        if len(l) >= 12:
            seen[l] = seen.get(l, 0) + 1
    dups = [k for k, v in seen.items() if v >= 2]
    if dups:
        issues.append(f"疑似重复表述 {len(dups)} 处，例如：{dups[0][:20]}...")
    yi = len(re.findall(r"一是|二是|三是|四是|五是", text))
    if yi >= 4:
        issues.append(f"出现 {yi} 处‘一是/二是…’，检查是否机械罗列缺乏层次")
    # 标题漂移：连续两个同级标题无正文
    prev_head = False
    for l in lines:
        is_head = bool(re.match(r"^#+\s|^\s*一、|^\s*[0-9]+[.、]", l))
        if is_head and prev_head:
            issues.append(f"连续标题无正文间隔：{l[:20]}...")
        prev_head = is_head
    return issues
