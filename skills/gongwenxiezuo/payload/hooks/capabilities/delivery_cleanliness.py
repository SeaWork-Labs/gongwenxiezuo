# -*- coding: utf-8 -*-
"""交付清洁度：检查正文是否混入非正文内容。"""
import re
import hard_anchors


def check(text, allow_ai_hint=True):
    issues = []
    for s in hard_anchors.FORBIDDEN_SUBSTRINGS:
        if s == "【AI生成提示】" and allow_ai_hint:
            continue
        if s in text:
            issues.append(f"正文含非正文内容：{s}")
    # 思考泄露：出现“首先/其次”式自我描述或“我将”等起草口吻
    if re.search(r"我将为你|下面我|作为你的|根据我的理解", text):
        issues.append("正文疑似混入起草者口吻/思考泄露")
    return issues
