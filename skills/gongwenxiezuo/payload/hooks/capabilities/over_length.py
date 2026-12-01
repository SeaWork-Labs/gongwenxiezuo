# -*- coding: utf-8 -*-
"""超长：检查是否超出用户要求的篇幅上限（如有）。"""
import re


def check(text, max_chars=None):
    if not max_chars:
        return []
    issues = []
    if len(text) > max_chars:
        issues.append(f"正文约 {len(text)} 字，超过要求的 {max_chars} 字上限，建议压缩铺垫与套话")
    return issues
