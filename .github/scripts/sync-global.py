#!/usr/bin/env python3
"""合并 QuixoticHeart/rule-set 的 gfw.list + proxy.list 到 rules/Global.list。

处理流程：
1. 读取 gfw.list + proxy.list，跳过空行与注释，规范化空白后按整行去重，
   得到上游并集。
2. 下载现网 Surge [Rule] 中位于 Global 之前、已启用的外部规则列表，
   加上现网 Global 之前的内联规则，组成「前置覆盖集」。
3. 从上游并集中删除 type + value 已出现在前置覆盖集里的规则：
   - 只比较「规则类型 + 值」，忽略策略列、no-resolve、extended-matching 等选项；
   - 只删除完全相同的 type + value，不做后缀包含等语义覆盖；
   - DOMAIN / DOMAIN-SUFFIX / DOMAIN-KEYWORD 即使主机名相同也是不同类型，
     互不删除（例如 musical.ly 的 SUFFIX 与 KEYWORD 都会保留）。
   这些规则在前面的列表里已经先匹配，删掉不会改变分流。
4. 自定义保留区（MARKER 之后）原样保留；写入时同样排除与上游重复的行，
   以及已被前置覆盖集命中的行。
5. 任一前置列表下载失败（或内容为空/无法解析）时以非 0 退出，不写出
   去重不完整的 Global.list，避免每日同步悄悄退回未去重状态。
6. 只有规则内容变化时才写文件，忽略仅时间戳变化。

用法：sync-global.py <gfw.list> <proxy.list> [输出路径]
"""

import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

MARKER = "# ===== 自定义规则（自动同步会保留此区域内容） ====="
HEADER = "# Global 分流规则（上游 QuixoticHeart/rule-set 的 gfw.list + proxy.list，每日自动同步）"
DEFAULT_OUT = "rules/Global.list"

USER_AGENT = "SurgeRules-sync-global/1.0 (+https://github.com/muktsoen/SurgeRules)"

# ===== 前置覆盖列表 =====
# 必须与现网 Surge [Rule] 里「Global 行之前、已启用」的外部列表保持同步。
# 下面这份以 2026-12-03 现网配置为准；现网配置变动时要同步修改这里。
# 注意：只包含 Global 之前的列表。China.asn.txt / China.domain-set.txt /
# GEOIP,CN 在 Global 之后，不能放入此集合，否则会把本应走 Global 的规则删掉，
# 使其掉到 DIRECT。已注释的列表（adrules、APNs、apple-proxy、香港资产）也不包含。
FRONT_URLS = [
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/Manga.list",
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/Emby.list",
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/Oracle.list",
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/德国资产.list",
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/kraken+krak.list",
    "https://github.com/xbl2/GZ/raw/refs/heads/main/Wise",
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/PayPal.list",
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/屏蔽微信热更新.list",
    "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/WeChat/WeChat.list",
    "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Twitter/Twitter.list",
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/AI.list",
    "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/Apple.list",
    "https://github.com/QuixoticHeart/rule-set/raw/refs/heads/ruleset/surge/youtube.list",
    "https://github.com/QuixoticHeart/rule-set/raw/refs/heads/ruleset/surge/google.list",
    "https://github.com/QuixoticHeart/rule-set/raw/refs/heads/ruleset/surge/gits.list",
    "https://raw.githubusercontent.com/QuixoticHeart/rule-set/refs/heads/ruleset/surge/microsoft.list",
    "https://raw.githubusercontent.com/VirgilClyne/GetSomeFries/main/ruleset/ASN.Telegram.list",
    "https://ruleset.skk.moe/List/ip/telegram.conf",
]

# 现网 Surge [Rule] 中 Global 之前的内联规则（只取 type + value）。
INLINE_FRONT_RULES = [
    "IP-CIDR,100.64.0.0/10",
    "DOMAIN,play.googleapis.com",
    "DOMAIN-SUFFIX,nxonearth.com",
    "DOMAIN-SUFFIX,schufa.de",
    "DOMAIN-SUFFIX,kikoff.com",
    "DOMAIN,push.20040513.xyz",
    "DOMAIN,cdn.zenithgrid.co",
    "DOMAIN-SUFFIX,voyagerinnovation.com",
    "DOMAIN-SUFFIX,voyagerapis.com",
    "DOMAIN,userlocations.googleapis.com",
    "DOMAIN-SUFFIX,jegotrip.com.cn",
    "DOMAIN-SUFFIX,jnu.edu.cn",
    "PROCESS-NAME,/Applications/SenPlayer.app/Contents/MacOS/SenPlayer",
    "DOMAIN,msmp.abchina.com.cn",
    "DOMAIN-SUFFIX,mastercard.com",
    "DOMAIN-KEYWORD,ultramobile",
    "IP-CIDR,208.54.0.0/16",
    "DOMAIN-SUFFIX,ctexcel.com",
    "PROCESS-NAME,/Applications/WeChat.app/",
    "PROCESS-NAME,/Applications/Muse.app/",
    "DOMAIN,tg.20040513.xyz",
]


def normalize_rule(line):
    """规范化一行规则；返回 None 表示空行/注释。

    去掉行尾的 ``// 注释``（GetSomeFries 等列表使用该写法），但保留
    URL-REGEX 里 ``https://`` 这样的内容（只匹配空白之后的 ``//``）。
    """
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    line = re.sub(r"\s+//.*$", "", line)
    fields = [re.sub(r"\s+", " ", field).strip() for field in line.split(",")]
    fields = [field for field in fields if field]
    if not fields:
        return None
    # Surge .list 没有策略列，第三列是 no-resolve 之类的选项，必须保留。
    return ",".join(fields)


def rule_key(rule):
    """返回用于前置覆盖比较的 (类型, 值)，忽略策略列与选项。"""
    fields = rule.split(",")
    rtype = fields[0].strip().upper()
    value = fields[1].strip() if len(fields) > 1 else ""
    return rtype, value


def read_rules(path):
    rules = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            rule = normalize_rule(line)
            if rule is not None:
                rules.append(rule)
    return rules


def parse_rules(text):
    rules = []
    for line in text.splitlines():
        rule = normalize_rule(line)
        if rule is not None:
            rules.append(rule)
    return rules


def encode_url(url):
    """对 URL 的 path 做百分号编码（兼容中文文件名），query 保持原样。"""
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit(
        (parts.scheme, parts.netloc, urllib.parse.quote(parts.path), parts.query, parts.fragment)
    )


def fetch_text(url, attempts=2):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(
                encode_url(url), headers={"User-Agent": USER_AGENT}
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read().decode("utf-8")
        except Exception as error:  # noqa: BLE001 - 需要把任何下载错误都变成失败
            last_error = error
            if attempt < attempts:
                time.sleep(2)
    raise RuntimeError(f"下载失败：{url}：{last_error}") from last_error


def fetch_front_keys():
    """下载全部前置列表并返回覆盖集；任一列表失败直接抛异常。"""
    rules = []
    for url in FRONT_URLS:
        text = fetch_text(url)
        parsed = parse_rules(text)
        if not parsed:
            raise RuntimeError(f"前置列表内容为空或无法解析：{url}")
        rules.extend(parsed)
        print(f"前置列表 {url}：{len(parsed)} 条规则")
    rules.extend(normalize_rule(rule) for rule in INLINE_FRONT_RULES)
    return {rule_key(rule) for rule in rules if rule is not None}


def read_custom(path, upstream, front_keys):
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
        if rule is None or rule in seen:
            continue
        # 自定义行如果已被前置列表覆盖，写进去也不会生效，直接跳过。
        if rule_key(rule) in front_keys:
            continue
        seen.add(rule)
        custom.append(rule)
    return custom


def main():
    if len(sys.argv) not in (3, 4):
        print(f"用法: {sys.argv[0]} <gfw.list> <proxy.list> [输出路径]", file=sys.stderr)
        return 2
    gfw_path, proxy_path = sys.argv[1], sys.argv[2]
    out_path = sys.argv[3] if len(sys.argv) == 4 else DEFAULT_OUT

    try:
        front_keys = fetch_front_keys()
    except Exception as error:  # noqa: BLE001
        # 前置列表不完整时绝不写出文件，否则会生成半去重的 Global.list。
        print(f"错误：{error}", file=sys.stderr)
        return 1

    # gfw 在前、proxy 在后，按整行去重并排序，输出稳定便于 diff。
    union = sorted(set(read_rules(gfw_path) + read_rules(proxy_path)))
    upstream = [rule for rule in union if rule_key(rule) not in front_keys]
    removed = len(union) - len(upstream)
    custom = read_custom(out_path, upstream, front_keys)

    bj = timezone(timedelta(hours=8))
    now = datetime.now(bj).strftime("%Y-%m-%d %H:%M:%S")
    total = len(upstream) + len(custom)
    lines = [
        HEADER,
        f"# 更新时间：{now}（北京时间）",
        f"# 上游并集：{len(union)} 条；去掉已被前置列表覆盖：{removed} 条；"
        f"自定义：{len(custom)} 条；最终：{total} 条",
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
            print(
                f"上游并集 {len(union)}，去掉前置重复 {removed}，"
                f"自定义 {len(custom)}，最终 {total} (无变化)"
            )
            return 0

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(
        f"上游并集 {len(union)}，去掉前置重复 {removed}，"
        f"自定义 {len(custom)}，最终 {total}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
