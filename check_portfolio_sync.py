#!/usr/bin/env python3
"""只读校验离线版，--write 根据数据源重新生成。"""
import argparse
from pathlib import Path
from docs.offline import render
import glob
import os
import re
import subprocess
import sys
from datetime import datetime

import yaml

repo = os.path.dirname(os.path.abspath(__file__))
portfolio = os.path.join(repo, "portfolio-single-file.html")
EMAIL_ARRAY_FILES = (
    os.path.join(repo, "_layouts", "default.html"),
    os.path.join(repo, "index_empty.html"),
)
DATA_PATTERNS = ("_data/**/*.yml", "_data/**/*.yaml")
CONTENT_PATTERNS = ("_projects/**/*.md", "_publications/**/*.md")


def load_data():
    """读取所有相关 YAML 数据文件。"""
    data = {}
    for pattern in DATA_PATTERNS:
        for path in glob.glob(os.path.join(repo, pattern), recursive=True):
            name = os.path.splitext(os.path.basename(path))[0]
            with open(path, encoding="utf-8") as f:
                data[name] = yaml.safe_load(f) or {}
    return data


def extract_email_from_codes(text):
    """提取 'var codes = [...]' 并用 String.fromCharCode 规则解码为邮箱；找不到返回 None。"""
    matches = re.findall(r"var codes\s*=\s*\[([^\]]+)\]", text)
    if not matches:
        return None
    try:
        return "".join(chr(int(c)) for c in re.split(r"\s*,\s*", matches[0]))
    except ValueError:
        return None


def check_email_arrays(data):
    """防抓取 JS 字符码数组必须与 social.yml 的 email 一致。"""
    expected = (data.get("social") or {}).get("email")
    if not expected:
        print("错误：_data/social.yml 缺少 email 字段。", file=sys.stderr)
        return False
    ok = True
    for path in EMAIL_ARRAY_FILES:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            print(f"错误：无法读取 {path}：{e}", file=sys.stderr)
            return False
        actual = extract_email_from_codes(text)
        if actual is None:
            print(f"错误：{path} 未找到 JS 字符码数组（var codes = [...]）。", file=sys.stderr)
            ok = False
        elif actual != expected:
            print(
                f"错误：{path} 的字符码数组解码为 {actual!r}，与 social.yml email {expected!r} 不一致。",
                file=sys.stderr,
            )
            ok = False
    if ok:
        print(f"邮箱 JS 字符码数组校验通过（{len(EMAIL_ARRAY_FILES)} 处与 social.yml 一致）。")
    return ok


def check_marker_freshness():
    """新鲜度校验：'最后同步'标记不得早于相关文件的最后提交日期。"""
    try:
        with open(portfolio, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print(f"错误：无法读取 {portfolio}：{e}", file=sys.stderr)
        return False

    m = re.search(r"最后同步：(\d{4}-\d{2}-\d{2})", text)
    if not m:
        print("错误：未找到'最后同步'标记（格式：最后同步：YYYY-MM-DD）。", file=sys.stderr)
        return False
    marker = datetime.strptime(m.group(1), "%Y-%m-%d").date()

    paths = []
    for pattern in DATA_PATTERNS + CONTENT_PATTERNS:
        paths.extend(glob.glob(os.path.join(repo, pattern), recursive=True))
    # 导航顺序是布局信息。导航文案由生成文件的完整比较验证。
    paths = [p for p in paths if Path(p).stem != "navigation"]
    if not paths:
        print("错误：未找到任何需要比对的数据/内容文件。", file=sys.stderr)
        return False

    proc = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--"] + paths,
        cwd=repo,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(f"错误：git log 执行失败：{proc.stderr.strip()}", file=sys.stderr)
        return False
    latest = proc.stdout.strip()
    if not latest:
        print("错误：未找到相关数据文件的提交记录。", file=sys.stderr)
        return False
    last_commit = datetime.strptime(latest, "%Y-%m-%d").date()

    if last_commit > marker:
        print(
            f"错误：数据文件最近提交日期（{last_commit}）晚于 portfolio 的'最后同步'标记（{marker}）。\n"
            "请运行 python update-date.py 更新内容与同步标记。",
            file=sys.stderr,
        )
        return False
    print(f"portfolio 同步检查通过（最后同步 {marker}，数据最后提交 {last_commit}）。")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="从当前数据源重新生成单文件")
    args = parser.parse_args()
    try:
        data = load_data()
        if not check_email_arrays(data):
            return 1
        expected = render(data)
        path = Path(portfolio)
        if args.write:
            temp = path.with_suffix(".html.tmp")
            temp.write_text(expected, encoding="utf-8", newline="\n")
            temp.replace(path)
        elif not path.exists() or path.read_text(encoding="utf-8") != expected:
            print("离线文件与源数据或模板不一致，运行 python check_portfolio_sync.py --write 重新生成。", file=sys.stderr)
            return 1
        return 0 if check_marker_freshness() else 1
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
        print(f"离线校验失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
