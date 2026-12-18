"""Read-only checks. Always finish both hosts before deciding the job result."""
import os
import subprocess
import time
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
SITES = (("主站", "https://chenchen913.pages.dev", "/en"),
         ("备用站", "https://chenchen913.github.io", "/en.html"))


def targets():
    # Removing or replacing sample content must not leave stale checks.
    project = next(iter(sorted((ROOT / "_projects").rglob("*.md"))), None)
    paper = next(iter(sorted((ROOT / "_publications").rglob("*.md"))), None)
    pdf = next(iter(sorted((ROOT / "assets/publications").glob("*.pdf"))), None)
    for label, base, en in SITES:
        yield label + "首页", base + "/", 'id="about"', 200
        yield label + "首页 canonical", base + "/", f'canonical" href="{base}/"', 200
        yield label + "英文首页", base + en, f'canonical" href="{base}{en}"', 200
        for folder, item, title in (("projects", project, "项目"), ("publications", paper, "论文")):
            if item:
                slug = item.relative_to(ROOT / ("_" + folder)).with_suffix("").as_posix()
                yield label + title, f"{base}/{folder}/{quote(slug)}/", 'id="detail-lang-btn"', 200
        if pdf:
            yield label + " PDF", base + "/" + quote(pdf.relative_to(ROOT).as_posix()), "%PDF-", 200
        yield label + " sitemap", base + "/sitemap.xml", f"<loc>{base}{en}</loc>", 200
        yield label + " 404", base + "/uptime-probe-404-check", "404", 404


def fetch(url, pdf):
    options = ["--range", "0-4"] if pdf else ["--compressed"]
    result = subprocess.run(["curl", "-sS", "--max-time", "25", *options, "-w", "%{http_code}", url],
                            capture_output=True)
    if result.returncode:
        return f"curl {result.returncode}", b""
    return result.stdout[-3:].decode(), result.stdout[:-3]


def probe(check, request, pause):
    _, url, needle, expected = check
    pdf = needle == "%PDF-"
    for attempt in range(3):
        if attempt:
            pause(3)
        code, body = request(url, pdf)
        status_ok = code == str(expected) or (pdf and code == "206")
        body_ok = body.startswith(b"%PDF-") if pdf else needle.encode() in body
        if status_ok and body_ok:
            return code, True
    return code, False


def run(request=fetch, pause=time.sleep):
    rows = []
    failed = 0
    for check in targets():
        code, ok = probe(check, request, pause)
        failed += int(not ok)
        rows.append(f"| [{check[0]}]({check[1]}) | {code} | {'通过' if ok else '失败'} |")
    report = "\n".join(["## 双站巡检", "", "| 检查 | HTTP | 结果 |", "|---|---|---|",
                        *rows, "", f"通过 {len(rows)-failed} 项，失败 {failed} 项。"])
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
            print(report, file=stream)
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(run())
