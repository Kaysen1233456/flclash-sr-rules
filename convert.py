#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 Shadowrocket 规则 sr_cnip_ad.conf 转成 mihomo / FlClash 可用的规则集（rule-provider）。

上游规则每天 08:00（北京时间）更新：
  https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/sr_cnip_ad.conf

用法：
  python convert.py                         # 自动下载上游最新 conf 后转换
  python convert.py --input sr_cnip_ad.conf # 用本地 conf 转换
  python convert.py --out-dir D:\\repo      # 指定输出目录（默认脚本所在目录）

输出（mihomo classical 规则集，payload 条目不带目标，目标写在 RULE-SET 规则里）：
  sr_cnip_ad_proxy.yaml   原规则里目标为 PROXY 的 389 条（域名后缀 / 关键字 / IP 段）
  sr_cnip_ad_reject.yaml  原规则里目标为 REJECT 的 6.4 万条（广告 / 跟踪域名）

原规则尾部两条不写进规则集，由 FlClash 扩展脚本里的普通规则承担：
  GEOIP,CN,DIRECT   -> 脚本里的同名规则
  FINAL,PROXY       -> 脚本沿用配置自身的末尾规则（MATCH,<代理组>）
"""

from __future__ import annotations

import argparse
import ipaddress
import os
import re
import sys
import urllib.request
from collections import Counter

UPSTREAM_URL = (
    "https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/sr_cnip_ad.conf"
)
PROXY_FILE = "sr_cnip_ad_proxy.yaml"
REJECT_FILE = "sr_cnip_ad_reject.yaml"

DOMAIN_RE = re.compile(r"^[A-Za-z0-9_](?:[A-Za-z0-9_.-]*[A-Za-z0-9_])?$")
SUPPORTED = {"DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6", "DOMAIN"}


def download(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "sr-to-mihomo/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_rules(conf_text: str) -> list[str]:
    """取出 [Rule] 段，去掉注释与空行。"""
    lines = conf_text.splitlines()
    try:
        start = lines.index("[Rule]") + 1
    except ValueError:
        sys.exit("找不到 [Rule] 段，确认输入的是 Shadowrocket 的 .conf 文件")
    end = len(lines)
    for i in range(start, len(lines)):
        if lines[i].strip().startswith("[") and lines[i].strip().endswith("]"):
            end = i
            break
    rules: list[str] = []
    for raw in lines[start:end]:
        text = raw.strip()
        if not text or text.startswith("#"):
            continue
        # 行内注释：原文件里只有一行带 "// ..."，直接截掉
        comment_at = text.find("//")
        if comment_at != -1:
            text = text[:comment_at].strip()
        if text:
            rules.append(text)
    return rules


def validate(rule_type: str, payload: str) -> str | None:
    """返回问题描述；None 表示合法。"""
    if rule_type in ("DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "DOMAIN"):
        if not DOMAIN_RE.match(payload):
            return f"域名不合法: {payload!r}"
        return None
    if rule_type in ("IP-CIDR", "IP-CIDR6"):
        try:
            ipaddress.ip_network(payload, strict=False)
        except ValueError as exc:
            return f"网段不合法: {payload!r} ({exc})"
        return None
    return f"未处理的规则类型: {rule_type}"


def write_provider(path: str, title: str, entries: list[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# {title}\n")
        fh.write("# 由 convert.py 从 sr_cnip_ad.conf 自动生成，请勿手工编辑\n")
        fh.write("payload:\n")
        for entry in entries:
            fh.write(f"  - {entry}\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="本地 sr_cnip_ad.conf 路径；不填则自动下载上游最新版")
    ap.add_argument("--out-dir", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()

    if args.input:
        print(f"[1/4] 读取本地文件: {args.input}")
        with open(args.input, encoding="utf-8", errors="replace") as fh:
            conf = fh.read()
    else:
        print(f"[1/4] 下载上游规则: {UPSTREAM_URL}")
        conf = download(UPSTREAM_URL)

    rules = parse_rules(conf)
    print(f"[2/4] [Rule] 段共 {len(rules)} 条")

    proxy: list[str] = []
    reject: list[str] = []
    skipped: list[str] = []
    problems: list[str] = []
    seen: set[str] = set()
    duplicates = 0
    kinds: Counter[str] = Counter()

    for rule in rules:
        fields = [part.strip() for part in rule.split(",")]
        if len(fields) < 3:
            skipped.append(rule)
            continue
        rule_type, target = fields[0].upper(), fields[-1].upper()
        payload = ",".join(fields[1:-1]).strip()

        if rule_type in ("GEOIP", "FINAL", "MATCH"):
            skipped.append(rule)  # 由脚本里的普通规则承担
            continue
        if rule_type not in SUPPORTED:
            skipped.append(rule)
            continue
        if target not in ("PROXY", "REJECT"):
            skipped.append(rule)
            continue

        issue = validate(rule_type, payload)
        if issue:
            problems.append(f"{rule}  ->  {issue}")
            continue

        entry = f"{rule_type},{payload}"
        if entry in seen:
            duplicates += 1
            continue
        seen.add(entry)
        kinds[rule_type] += 1
        (proxy if target == "PROXY" else reject).append(entry)

    print(f"[3/4] PROXY {len(proxy)} 条, REJECT {len(reject)} 条, 去重 {duplicates} 条, 跳过 {len(skipped)} 条")
    for line in skipped:
        print(f"      跳过(脚本/普通规则承担): {line}")
    if problems:
        print(f"      有 {len(problems)} 条未通过校验（已丢弃）:")
        for line in problems[:20]:
            print(f"        {line}")

    os.makedirs(args.out_dir, exist_ok=True)
    proxy_path = os.path.join(args.out_dir, PROXY_FILE)
    reject_path = os.path.join(args.out_dir, REJECT_FILE)
    write_provider(proxy_path, "sr_cnip_ad PROXY 规则（走代理）", proxy)
    write_provider(reject_path, "sr_cnip_ad REJECT 规则（广告/跟踪拦截）", reject)
    print(f"[4/4] 已写出:\n      {proxy_path} ({os.path.getsize(proxy_path)} bytes)\n      {reject_path} ({os.path.getsize(reject_path)} bytes)")
    print("      规则类型分布:", dict(kinds))


if __name__ == "__main__":
    main()
