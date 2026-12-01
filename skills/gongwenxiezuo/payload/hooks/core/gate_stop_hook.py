#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交付门禁核心（本地，无外部依赖）。

读取 hooks/host-capabilities.json，依次运行启用的能力，汇总结果。
任一位于 block_on 的能力判定不通过，则返回 block=true。

用法：
  python3 hooks/core/gate_stop_hook.py --input <草稿文件> [--max-chars N] [--min-chars N]
返回 JSON：{"block": bool, "issues": [...]}
"""
import json
import os
import sys

HOOKS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HOOKS_DIR, "capabilities"))
sys.path.insert(0, os.path.join(HOOKS_DIR, "shared"))

import delivery_cleanliness
import repetition_cleanup
import over_length
import under_length
import protective_expansion


def load_host_capabilities():
    path = os.path.join(HOOKS_DIR, "host-capabilities.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"enabled": True, "allow_ai_hint_in_body": True,
            "capabilities": {}, "block_on": ["delivery_cleanliness"]}


def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def run(text, caps, cli_max=None, cli_min=None):
    issues = []
    c = caps.get("capabilities", {})
    allow_hint = caps.get("allow_ai_hint_in_body", True)

    if c.get("delivery_cleanliness", {}).get("enabled"):
        issues += delivery_cleanliness.check(text, allow_ai_hint=allow_hint)
    if c.get("repetition_cleanup", {}).get("enabled"):
        issues += repetition_cleanup.check(text)
    if c.get("protective_expansion", {}).get("enabled"):
        issues += protective_expansion.check(text)

    max_chars = cli_max or c.get("over_length", {}).get("max_chars") or 0
    if c.get("over_length", {}).get("enabled") and max_chars:
        issues += over_length.check(text, max_chars)
    min_chars = cli_min or c.get("under_length", {}).get("min_chars") or 0
    if c.get("under_length", {}).get("enabled") and min_chars:
        issues += under_length.check(text, min_chars)

    block_on = set(caps.get("block_on", []))
    block = False
    if "delivery_cleanliness" in block_on:
        # 清洁度问题直接阻断
        if any("非正文内容" in i or "思考泄露" in i for i in issues):
            block = True
    return block, issues


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--max-chars", type=int, default=0)
    ap.add_argument("--min-chars", type=int, default=0)
    args = ap.parse_args()

    caps = load_host_capabilities()
    if not caps.get("enabled", True):
        print(json.dumps({"block": False, "issues": [], "note": "门禁未启用"}, ensure_ascii=False))
        return 0

    if not os.path.exists(args.input):
        print(json.dumps({"block": False, "issues": [f"文件不存在：{args.input}"]}, ensure_ascii=False))
        return 0

    text = read_text(args.input)
    block, issues = run(text, caps, args.max_chars or None, args.min_chars or None)
    print(json.dumps({"block": block, "issues": issues}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
