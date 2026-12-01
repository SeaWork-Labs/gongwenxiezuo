# -*- coding: utf-8 -*-
"""欠长：检查是否低于用户明确要求的字数下限（如有）。"""


def check(text, min_chars=None):
    if not min_chars:
        return []
    issues = []
    if len(text) < min_chars:
        issues.append(f"正文约 {len(text)} 字，低于要求的 {min_chars} 字下限，建议补充已给事实")
    return issues
