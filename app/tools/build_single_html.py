#!/usr/bin/env python3
"""把 src/main/assets 打包为一个可离线双击运行的单文件 HTML。"""

from __future__ import annotations

import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "src" / "main" / "assets"
OUT = ROOT / "dist" / "奇门遁甲排盘.html"
ICON = ROOT / "src" / "main" / "res" / "mipmap-mdpi" / "ic_launcher.png"

MIME = {
    ".otf": "font/otf",
    ".ttf": "font/ttf",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".png": "image/png",
    ".svg": "image/svg+xml",
}


def data_uri(path: Path) -> str:
    mime = MIME.get(path.suffix.lower(), "application/octet-stream")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def inline_css(href: str) -> str:
    css_path = (ASSETS / href).resolve()
    css = css_path.read_text(encoding="utf-8")

    def replace_url(match: re.Match[str]) -> str:
        url = match.group(1).strip().strip("\"'")
        if url.startswith("data:") or "://" in url:
            return match.group(0)
        target = (css_path.parent / url).resolve()
        if not target.is_file():
            raise FileNotFoundError(f"CSS 引用的资源不存在: {url}")
        return f'url("{data_uri(target)}")'

    css = re.sub(r"url\(\s*([^)]+?)\s*\)", replace_url, css)
    css = css.replace("</style", "<\\/style")
    return f'<style data-source="{href}">\n{css}\n</style>'


def inline_js(src: str) -> str:
    js_path = (ASSETS / src).resolve()
    js = js_path.read_text(encoding="utf-8")
    js = re.sub(r"</script", r"<\\/script", js, flags=re.IGNORECASE)
    return f'<script data-source="{src}">\n{js}\n</script>'


def main() -> None:
    html = (ASSETS / "index.html").read_text(encoding="utf-8")

    def replace_link(match: re.Match[str]) -> str:
        tag = match.group(0)
        href_match = re.search(r'href="([^"]+)"', tag)
        if "stylesheet" not in tag or not href_match:
            return tag
        return inline_css(href_match.group(1))

    html = re.sub(r"<link\b[^>]*>", replace_link, html)

    def replace_script(match: re.Match[str]) -> str:
        return inline_js(match.group(1))

    html = re.sub(
        r'<script\s+src="([^"]+)"\s*>\s*</script>',
        replace_script,
        html,
    )

    if ICON.is_file():
        favicon = f'<link rel="icon" type="image/png" href="{data_uri(ICON)}" />'
        html = re.sub(r"(<title>.*?</title>)", r"\1\n" + favicon.replace("\\", "\\\\"), html, count=1)

    leftovers = [
        line.strip()
        for line in html.splitlines()
        if re.search(r'<(?:script|link|img)\b[^>]*(?:src|href)="(?!data:)[^"]+"', line)
    ]
    if leftovers:
        raise RuntimeError("仍有外部引用未内联:\n" + "\n".join(leftovers))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8", newline="\n")
    size_mb = OUT.stat().st_size / 1024 / 1024
    print(f"built: {OUT} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
