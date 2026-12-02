#!/usr/bin/env python3
"""合并 QuixoticHeart/rule-set 的 gfw.list + proxy.list 到 rules/Global.list。

- 跳过空行与注释
- 保留规则类型、值以及 no-resolve 等选项（Surge .list 不含策略列）
- 空白规范化后按整行去重；同一主机的不同类型规则（如 DOMAIN-SUFFIX 与
  DOMAIN-KEYWORD）都会保留
- rules/Global.list 中自定义保留区的内容会原样带到新文件，并排除与上游重复的行

用法：sync-global.py <gfw.list> <proxy.list> [输出路径]
"""

import os
import re
import sys
from datetime import datetime, timedelta, timezone

MARKER = "# ===== 自定义规则（自动同步会保留此区域内容） ====="
HEADER = "# Global 分流规则（上游 QuixoticHeart/rule-set 的 gfw.list + proxy.list，每日自动同步）"
DEFAULT_OUT = "rules/Global.list"


def normalize_rule(line):
    """规范化一行规则；返回 None 表示空行/注释。"""
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    fields = [re.sub(r"\s+", " ", field).strip() for field in line.split(",")]
    fields = [field for field in fields if field]
    # Surge .list 没有策略列，上游第三列是 no-resolve 之类的选项，必须保留。
    return ",".join(fields)


def read_upstream(path):
    rules = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            rule = normalize_rule(line)
            if rule is not None:
                rules.append(rule)
    return rules


def read_custom(path, upstream):
    """读取旧文件保留区；兼容没有保留区的旧文件。"""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        old = f.read().splitlines()
    if MARKER in old:
        candidates = old[old.index(MARKER) + 1:]
    else:
        candidates = old
    custom, seen = [], set(upstream)
    for line in candidates:
        rule = normalize_rule(line)
        if rule is not None and rule not in seen:
            seen.add(rule)
            custom.append(rule)
    return custom


def main():
    if len(sys.argv) not in (3, 4):
        print(f"用法: {sys.argv[0]} <gfw.list> <proxy.list> [输出路径]", file=sys.stderr)
        return 2
    gfw_path, proxy_path = sys.argv[1], sys.argv[2]
    out_path = sys.argv[3] if len(sys.argv) == 4 else DEFAULT_OUT

    # gfw 在前、proxy 在后，按整行去重并排序，输出稳定便于 diff。
    upstream = sorted(set(read_upstream(gfw_path) + read_upstream(proxy_path)))
    custom = read_custom(out_path, upstream)

    bj = timezone(timedelta(hours=8))
    now = datetime.now(bj).strftime("%Y-%m-%d %H:%M:%S")
    total = len(upstream) + len(custom)
    lines = [
        HEADER,
        f"# 更新时间：{now}（北京时间）",
        f"# 规则总数：{total}（上游 {len(upstream)}，自定义 {len(custom)}）",
        "",
        *upstream,
        "",
        MARKER,
        *custom,
    ]

    # 只有规则内容变化才写文件，避免每天仅时间戳变化也产生提交。
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as f:
            old = f.read().splitlines()
        if len(old) == len(lines) and all(
            a == b for i, (a, b) in enumerate(zip(old, lines)) if i != 1
        ):
            print(f"upstream={len(upstream)} custom={len(custom)} total={total} (无变化)")
            return 0

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"upstream={len(upstream)} custom={len(custom)} total={total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
