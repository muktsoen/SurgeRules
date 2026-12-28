import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UPSTREAM_MODULE = "https://raw.githubusercontent.com/Tag36/Surge/refs/heads/main/cmcc.sgmodule"
TARGET_REPO_RAW = "https://raw.githubusercontent.com/muktsoen/SurgeRules/main/"
TARGET_MODULE_PATH = "ChinaMobile.sgmodule"
UA = "Mozilla/5.0 (compatible; SurgeRules-Sync/1.0)"
RAW_PATTERN = re.compile(
    r'https://raw\.githubusercontent\.com/Tag36/Surge/(?:refs/heads/)?main/([^?\s,"\']+)(\?[^\s,"\']*)?'
)


def fetch_checked(url: str, min_bytes: int = 100) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status = getattr(resp, "status", 200)
            if status != 200:
                raise RuntimeError(f"HTTP {status} for {url}")
            raw = resp.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} for {url}") from e
    except Exception as e:
        raise RuntimeError(f"Fetch failed for {url}: {e}") from e

    if len(raw) < min_bytes:
        raise RuntimeError(f"Content too small ({len(raw)} bytes < {min_bytes}) for {url}")

    text = raw.decode("utf-8")
    head = text[:500].lstrip().lower()
    if head.startswith("<!doctype html") or head.startswith("<html"):
        raise RuntimeError(f"Received HTML error page instead of expected content for {url}")
    return text


def main() -> None:
    dry_run = "--dry-run" in sys.argv

    # 1. 拉取并校验上游模块文件
    module_text = fetch_checked(UPSTREAM_MODULE, min_bytes=500)
    if "[Script]" not in module_text or "[MITM]" not in module_text:
        raise RuntimeError("Upstream module missing [Script] or [MITM] section; aborting to protect local mirror.")

    # 2. 解析所有引用的 Tag36/Surge 远程脚本 URL
    matches = list(RAW_PATTERN.finditer(module_text))
    if not matches:
        raise RuntimeError("No Tag36/Surge script-path URLs found in upstream module; aborting.")

    unique_files = sorted({m.group(1) for m in matches})
    staged_scripts = {}
    for filename in unique_files:
        safe_name = os.path.basename(filename)
        if safe_name != filename or ".." in filename:
            raise RuntimeError(f"Unsafe script path detected: {filename}")
        fetch_url = f"https://raw.githubusercontent.com/Tag36/Surge/refs/heads/main/{urllib.parse.quote(filename)}"
        print(f"Fetching script: {fetch_url}")
        js_text = fetch_checked(fetch_url, min_bytes=1024)
        staged_scripts[filename] = js_text
        print(f"  OK: {filename} ({len(js_text.encode('utf-8'))} bytes)")

    # 3. 重写 script-path 指向 muktsoen/SurgeRules（保留 ?v= 查询参数）
    rewritten_module = RAW_PATTERN.sub(
        lambda m: f"{TARGET_REPO_RAW}{m.group(1)}{m.group(2) or ''}",
        module_text,
    )

    if "Tag36/Surge" in rewritten_module:
        raise RuntimeError("Found unrewritten Tag36/Surge reference after rewrite; aborting.")

    if dry_run:
        print(f"DRY-RUN OK: would write {unique_files + [TARGET_MODULE_PATH]}")
        return

    # 4. 全部校验通过后才写入工作区（避免部分失败或上游 404/删除污染仓库）
    for filename, js_text in staged_scripts.items():
        with open(filename, "w", encoding="utf-8", newline="\n") as f:
            f.write(js_text)

    with open(TARGET_MODULE_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(rewritten_module)

    with open("/tmp/cmcc_files.txt", "w", encoding="utf-8") as f:
        for filename in unique_files:
            f.write(f"{filename}\n")
        f.write(f"{TARGET_MODULE_PATH}\n")

    print("All upstream files fetched, verified, and staged successfully.")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"ERROR (mirror untouched): {err}", file=sys.stderr)
        sys.exit(1)
