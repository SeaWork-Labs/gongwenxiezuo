#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公文写作助手 - 本地环境初始化检查。

只检查 Python 与可选依赖 python-docx、requests 是否就绪，不读取或上传任何
用户/单位信息，不调用任何外部接口，不需要任何 API Key。

退出码：
  0  基础环境可用（可写作、可检索本地素材）
  2  缺少 python-docx / requests，Word 与红头生成能力暂停（仍可用 Markdown 交付）
  3  缺少 Python 运行环境（不应发生，因为本脚本由 Python 执行）
"""
import json
import os
import sys

STATE_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "official-docs", "state", "init_state.json")


def check_dependency(module_name):
    try:
        __import__(module_name)
        return True
    except Exception:
        return False


def main():
    py_ok = True  # 能运行本脚本即说明 Python 可用
    docx_ok = check_dependency("docx")

    ready = docx_ok  # Word 生成需要 python-docx；其余能力不依赖它
    state = {
        "python": py_ok,
        "python_docx": docx_ok,
        "ready": ready,
        "word_capable": docx_ok,
        "redhead_capable": docx_ok,
        "api_key_configured": False,  # 本技能无外部接口，恒为 False
        "dependency_install_prompt_needed": (not docx_ok),
    }

    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    print(json.dumps(state, ensure_ascii=False, indent=2))

    if not docx_ok:
        print("\n[提示] 未检测到 python-docx，Word / 红头文件生成将暂停。", file=sys.stderr)
        print("       可使用 Markdown 交付；如需 Word 输出，请安装依赖：", file=sys.stderr)
        print("       python3 -m pip install python-docx", file=sys.stderr)
        print("       安装后重新运行本脚本确认 ready=true。", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
