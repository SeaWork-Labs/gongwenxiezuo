#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
宿主适配器示例（本地）。

不同宿主（codebuddy / claude-code / codex / kimi-code / qwen-code / zcode）在交付前事件
调用本适配器，由本适配器把草稿传入核心门禁并解析结果。各宿主可在 adapters/ 下提供同名
适配脚本，统一调用 core/gate_stop_hook.py。

用法：
  python3 hooks/adapters/host_gate_adapter.py <草稿文件>
返回 0 表示可交付；返回 1 表示被门禁拦截（并打印问题清单）。
"""
import json
import os
import subprocess
import sys

HOOKS_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORE = os.path.join(HOOKS_DIR, "core", "gate_stop_hook.py")


def main():
    if len(sys.argv) < 2:
        print("用法：host_gate_adapter.py <草稿文件>", file=sys.stderr)
        return 2
    draft = sys.argv[1]
    if not os.path.exists(draft):
        print(f"[错误] 草稿文件不存在：{draft}", file=sys.stderr)
        return 2

    proc = subprocess.run([sys.executable, CORE, "--input", draft],
                          capture_output=True, text=True)
    try:
        result = json.loads(proc.stdout)
    except Exception:
        print("[门禁] 解析失败，放行：", proc.stdout, file=sys.stderr)
        return 0

    if result.get("block"):
        print("[交付门禁] 拦截交付，请修改后重试：", file=sys.stderr)
        for i in result.get("issues", []):
            print("  - " + i, file=sys.stderr)
        return 1
    if result.get("issues"):
        print("[交付门禁] 提示（未阻断）：")
        for i in result.get("issues", []):
            print("  - " + i)
    return 0


if __name__ == "__main__":
    sys.exit(main())
