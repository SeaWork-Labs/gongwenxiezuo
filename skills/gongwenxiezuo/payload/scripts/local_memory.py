#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公文写作助手 - 本地个人素材库与写作偏好管理（无外部接口、不上传）。

素材库 knowledge-base/ 与偏好 config/writing_preferences.json 均为本机私有状态。

子命令：
  kb save <file> --category <分类> --tags <标签> --note <备注> [--title <标题>]
  kb list [--category <分类>] [--tag <标签>]
  kb search <关键词> [--category <分类>]
  kb remove <素材ID>          # 必须先经用户确认
  pref save --type <content|format|phrasing> --scope <通用或文种> --rule <偏好> [--source <来源>]
  pref list [--type <类型>] [--scope <范围>]
  pref remove <偏好ID>        # 必须先经用户确认
"""
import argparse
import json
import os
import re
import shutil
import sys
import time

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_DIR = os.path.join(SKILL_DIR, "knowledge-base")
PREF_FILE = os.path.join(SKILL_DIR, "config", "writing_preferences.json")
CATEGORIES = ["unit-profile", "policy", "data", "past-docs", "business-rules", "misc"]

ID_RE = re.compile(r"^[0-9a-fA-F]{8}$")


def now_id():
    return format(int(time.time() * 1000) & 0xFFFFFFFF, "08x")


def ensure_dirs():
    os.makedirs(KB_DIR, exist_ok=True)


def load_prefs():
    if os.path.exists(PREF_FILE):
        try:
            with open(PREF_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []


def save_prefs(prefs):
    os.makedirs(os.path.dirname(PREF_FILE), exist_ok=True)
    with open(PREF_FILE, "w", encoding="utf-8") as f:
        json.dump(prefs, f, ensure_ascii=False, indent=2)


# ---------- 素材库 ----------
def kb_save(file_path, category, tags, note, title):
    if category not in CATEGORIES:
        print(f"[错误] 分类必须是：{', '.join(CATEGORIES)}", file=sys.stderr)
        return 1
    if not os.path.exists(file_path):
        print(f"[错误] 素材文件不存在：{file_path}", file=sys.stderr)
        return 1
    ensure_dirs()
    sid = now_id()
    dest_dir = os.path.join(KB_DIR, category)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, f"{sid}_{os.path.basename(file_path)}")
    shutil.copy2(file_path, dest)
    meta = {
        "id": sid,
        "category": category,
        "tags": [t.strip() for t in (tags or "").split(",") if t.strip()],
        "note": note or "",
        "title": title or os.path.basename(file_path),
        "saved_at": int(time.time()),
        "path": dest,
    }
    meta_path = os.path.join(dest_dir, f"{sid}.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"已保存素材：{sid} -> {dest}")
    return 0


def kb_list(category, tag):
    ensure_dirs()
    items = []
    for cat in (os.listdir(KB_DIR) if os.path.isdir(KB_DIR) else []):
        cdir = os.path.join(KB_DIR, cat)
        if not os.path.isdir(cdir):
            continue
        for fn in os.listdir(cdir):
            if not fn.endswith(".json"):
                continue
            with open(os.path.join(cdir, fn), "r", encoding="utf-8") as f:
                m = json.load(f)
            if category and m.get("category") != category:
                continue
            if tag and tag not in m.get("tags", []):
                continue
            items.append(m)
    if not items:
        print("（素材库为空或无匹配）")
        return 0
    for m in items:
        print(f"[{m['id']}] {m['title']} | {m['category']} | 标签:{','.join(m.get('tags',[]))} | {m.get('note','')}")
    return 0


def kb_search(keyword, category):
    ensure_dirs()
    kw = keyword.lower()
    hits = []
    for cat in (os.listdir(KB_DIR) if os.path.isdir(KB_DIR) else []):
        cdir = os.path.join(KB_DIR, cat)
        if not os.path.isdir(cdir):
            continue
        for fn in os.listdir(cdir):
            if not fn.endswith(".json"):
                continue
            with open(os.path.join(cdir, fn), "r", encoding="utf-8") as f:
                m = json.load(f)
            hay = (m.get("title", "") + m.get("note", "") + " ".join(m.get("tags", []))).lower()
            if kw in hay and (not category or m.get("category") == category):
                hits.append(m)
    if not hits:
        print("（未检索到匹配素材）")
        return 0
    for m in hits:
        print(f"[{m['id']}] {m['title']} | {m['category']} | {m.get('path','')}")
    return 0


def kb_remove(sid):
    ensure_dirs()
    for cat in os.listdir(KB_DIR):
        cdir = os.path.join(KB_DIR, cat)
        if not os.path.isdir(cdir):
            continue
        for fn in os.listdir(cdir):
            if fn.endswith(".json") and fn.startswith(sid):
                with open(os.path.join(cdir, fn), "r", encoding="utf-8") as f:
                    m = json.load(f)
                data_path = m.get("path")
                os.remove(os.path.join(cdir, fn))
                if data_path and os.path.exists(data_path):
                    os.remove(data_path)
                print(f"已删除素材：{sid}")
                return 0
    print(f"[错误] 未找到素材：{sid}", file=sys.stderr)
    return 1


# ---------- 偏好 ----------
def pref_save(ptype, scope, rule, source):
    if ptype not in ("content", "format", "phrasing"):
        print("[错误] 偏好类型必须是 content / format / phrasing", file=sys.stderr)
        return 1
    prefs = load_prefs()
    pid = now_id()
    prefs.append({
        "id": pid,
        "type": ptype,
        "scope": scope or "通用",
        "rule": rule,
        "source": source or "",
        "saved_at": int(time.time()),
    })
    save_prefs(prefs)
    print(f"已保存偏好：{pid} ({ptype}/{scope}) {rule}")
    return 0


def pref_list(ptype, scope):
    prefs = load_prefs()
    if not prefs:
        print("（暂无写作偏好）")
        return 0
    for p in prefs:
        if ptype and p.get("type") != ptype:
            continue
        if scope and p.get("scope") != scope:
            continue
        print(f"[{p['id']}] {p['type']}/{p['scope']} | {p['rule']}")
    return 0


def pref_remove(pid):
    prefs = load_prefs()
    new = [p for p in prefs if p.get("id") != pid]
    if len(new) == len(prefs):
        print(f"[错误] 未找到偏好：{pid}", file=sys.stderr)
        return 1
    save_prefs(new)
    print(f"已删除偏好：{pid}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")

    kb = sub.add_parser("kb")
    kb_sub = kb.add_subparsers(dest="action")
    s = kb_sub.add_parser("save")
    s.add_argument("file")
    s.add_argument("--category", required=True)
    s.add_argument("--tags", default="")
    s.add_argument("--note", default="")
    s.add_argument("--title", default="")
    s2 = kb_sub.add_parser("list")
    s2.add_argument("--category", default="")
    s2.add_argument("--tag", default="")
    s3 = kb_sub.add_parser("search")
    s3.add_argument("keyword")
    s3.add_argument("--category", default="")
    s4 = kb_sub.add_parser("remove")
    s4.add_argument("id")

    pf = sub.add_parser("pref")
    pf_sub = pf.add_subparsers(dest="action")
    ps = pf_sub.add_parser("save")
    ps.add_argument("--type", required=True)
    ps.add_argument("--scope", default="通用")
    ps.add_argument("--rule", required=True)
    ps.add_argument("--source", default="")
    pl = pf_sub.add_parser("list")
    pl.add_argument("--type", default="")
    pl.add_argument("--scope", default="")
    pr = pf_sub.add_parser("remove")
    pr.add_argument("id")

    args = ap.parse_args()
    if args.cmd == "kb":
        if args.action == "save":
            return kb_save(args.file, args.category, args.tags, args.note, args.title)
        if args.action == "list":
            return kb_list(args.category, args.tag)
        if args.action == "search":
            return kb_search(args.keyword, args.category)
        if args.action == "remove":
            return kb_remove(args.id)
    if args.cmd == "pref":
        if args.action == "save":
            return pref_save(args.type, args.scope, args.rule, args.source)
        if args.action == "list":
            return pref_list(args.type, args.scope)
        if args.action == "remove":
            return pref_remove(args.id)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
