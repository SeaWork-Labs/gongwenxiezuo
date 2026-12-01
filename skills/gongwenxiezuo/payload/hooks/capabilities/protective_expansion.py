# -*- coding: utf-8 -*-
"""扩写防护：检查是否补写了材料没有的责任、时限、下一步、整改等（仅作提示，不硬阻断）。"""
import hard_anchors


def check(text):
    issues = []
    for m in hard_anchors.EXPANSION_MARKERS:
        if m in text:
            issues.append(f"出现‘{m}’，请确认材料是否已给出对应事实，避免补写未给内容")
    return issues
