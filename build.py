"""Build ordinary static HTML pages with the Python standard library."""

from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from mimetypes import guess_type
from pathlib import Path
from posixpath import relpath
import re
from shutil import copytree
from urllib.parse import urlsplit

from pinyin import zhuyin_to_pinyin

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
ROUTES = json.loads((ROOT / "routes.json").read_text(encoding="utf-8"))
DOCUMENT = (ROOT / "document.html").read_text(encoding="utf-8")
STYLES = ("mockup.css", "site.css", "letters.css", "sui-edition.css")
PRONUNCIATION_FILES = {
    "reader": CONTENT / "pronunciation" / "yue.json",
    "reader-yan": CONTENT / "pronunciation" / "yan.json",
}


def read(path):
    return path.read_text(encoding="utf-8")


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def prefix(route):
    return "../" * len(Path(route["path"]).parts)


def page_url(current, target):
    destination = ROUTES[target]["path"] or "."
    relative = relpath(destination, current["path"] or ".")
    return relative + "/"


def preview_url(target, fragment=""):
    return "#/" + ROUTES[target]["path"] + ("?" + fragment if fragment else "")


def render_content(route_id, url, assets, manuscript=None, zhuyin_review=False):
    route = ROUTES[route_id]
    content = read(CONTENT / route["content"])
    if route_id in PRONUNCIATION_FILES:
        data = json.loads(read(PRONUNCIATION_FILES[route_id]))
        verified = data["status"] == "verified" and not data["unresolved"]
        if zhuyin_review or verified:
            content = render_pronunciation(content, data, verified, route_id)
    if "<!-- manuscript -->" in content and manuscript:
        content = content.replace("<!-- manuscript -->", read(manuscript / "companion.html"))
    else:
        content = content.replace("<!-- manuscript -->", "")

    if route.get("parent") == "letters":
        content = (
            '<section class="page rose letters-page letter-reading" id="letters">'
            '<div class="wrap"><div class="letter-collection-body">'
            + content + '</div></div></section>'
        )

    def replace_route(match):
        target, fragment = match.groups()
        return url(target, fragment or "")

    return re.sub(r"\{\{route:([\w-]+)\}\}(?:#([\w-]+))?", replace_route, content).replace(
        "{{asset}}", assets
    )


def render_pronunciation(content, data, verified, route_id):
    sections = data["sections"]
    readings = {reading for tokens in sections.values() for _, reading in tokens if reading}
    romanizations = {reading: zhuyin_to_pinyin(reading) for reading in sorted(readings)}
    payload = json.dumps(
        {"sections": sections, "pinyin": romanizations}, ensure_ascii=False,
    ).replace("<", r"\u003c")
    yan = route_id == "reader-yan"
    controls = (
        '<div class="pronunciation-controls" hidden>'
        '<p id="yue-pronunciation-label" class="pronunciation-label">'
        'Pronunciation assistance · <span lang="zh-Hant">讀音輔助</span></p>'
        '<div class="pronunciation-options" role="group" aria-labelledby="yue-pronunciation-label" '
        'aria-describedby="yue-pronunciation-help">'
        '<button type="button" data-pronunciation-option="off" aria-pressed="true">Off</button>'
        '<button type="button" data-pronunciation-option="zhuyin" aria-pressed="false">'
        '<span lang="zh-Hant">注音</span> Zhuyin</button>'
        '<button type="button" data-pronunciation-option="pinyin" aria-pressed="false">'
        '<span lang="zh-Hant">拼音</span> Pinyin</button></div>'    
        '<p id="yue-pronunciation-help">Choose Zhuyin (Bopomofo) or Hanyu Pinyin to display Mandarin '
        'pronunciation annotations. Both systems use the same readings, based primarily on '
        'Taiwan’s Ministry of Education dictionary.'
        '<br><span lang="zh-Hant">可選擇注音符號或漢語拼音輔助閱讀，兩者均依相同讀音標示，'
        '主要參照臺灣教育部《重編國語辭典修訂本》，並依文義校訂。</span> '
        '<a href="https://dict.revised.moe.edu.tw/" lang="zh-Hant">教育部《重編國語辭典修訂本》</a></p>'
        '</div>'
    )
    content = content.replace("<!-- pronunciation-controls -->", controls)
    content = content.replace(
        "<!-- pronunciation-data -->",
        f'<script type="application/json" data-pronunciation-data>{payload}</script>',
    )
    
    if verified:
        editorial_note = (
            '燕王名「倓」在本篇讀ㄊㄢˊ（tán）；'
            '<a href="https://zh.wikisource.org/wiki/資治通鑒_(胡三省音注)/卷180">'
            '胡三省《資治通鑑》卷一八〇音注</a>'
            '於此名注「徒甘翻」，「燕」注「因肩翻」（今讀ㄧㄢ，yān）。'
            if yan else
            '越王名「侗」在本篇讀ㄊㄨㄥˊ（tóng）；'
            '胡三省《資治通鑑》卷一八三另注「侗，音通」（ㄊㄨㄥ，tōng）。'
            '「還生佛家」的「還」取「再」義，讀ㄏㄞˊ（hái）。'
        )
        content = content.replace(
            "<!-- pronunciation-attribution -->",
            '<p class="pronunciation-attribution" lang="zh-Hant" hidden>'
            '讀音以臺灣教育部'
            '<a href="https://dict.revised.moe.edu.tw/">《重編國語辭典修訂本》</a>'
            '為主要參考，並依文義校訂。'
            f'{editorial_note}</p>',
        )
    return content



def metadata(route, site_url):
    if not site_url:
        return '<meta name="robots" content="noindex, nofollow">'
    address = escape(site_url + (route["path"] + "/" if route["path"] else ""))
    image = escape(site_url + "assets/" + route.get("image", "media/social-card.jpg"))
    return (
        f'<link rel="canonical" href="{address}">\n'
        f'  <meta property="og:url" content="{address}">\n'
        f'  <meta property="og:image" content="{image}">\n'
        f'  <meta name="twitter:image" content="{image}">'
    )


def navigation(route_id, url):
    active = ROUTES[route_id].get("parent", route_id)
    links = []
    for name, route in ROUTES.items():
        if "nav" in route:
            current = ""
            if name == active:
                current = ' aria-current="page"' if name == route_id else ' aria-current="location"'
            links.append(f'<a href="{url(name)}"{current}>{escape(route["nav"])}</a>')
    return "\n    " + "\n    ".join(links) + "\n  "


def render_document(route_id, content, url, assets, site_url="", extra=""):
    route = ROUTES[route_id]
    title = (route["title"] + " | Katherine Liang") if route_id != "home" else (
        "Katherine Liang | " + route["title"]
    )
    html = DOCUMENT.format(
        title=escape(title),
        description=escape(route["description"]),
        og_type="article" if route.get("parent") in {"letters", "sui"} else "website",
        metadata=metadata(route, site_url),
        assets=assets,
        home=url("home"),
        nav=navigation(route_id, url),
        content=content,
        extra=extra,
    )
    # Only the visual archive uses the dark viewing-room design.
    return html.replace("<body>", '<body class="gallery-route">', 1) if route_id == "gallery" else html


def analytics_configuration(site_url):
    config = json.loads(read(ROOT / "analytics.json"))
    if site_url != config["site_url"] or not config["website_id"]:
        return None
    tracker = urlsplit(config["tracker_url"])
    if (tracker.scheme != "https" or tracker.hostname != "cloud.umami.is"
            or tracker.netloc != tracker.hostname or tracker.query or tracker.fragment
            or tracker.path != "/script.js"):
        raise ValueError("Use the official HTTPS script URL from Umami Cloud")
    if not re.fullmatch(
        r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", config["website_id"]
    ):
        raise ValueError("Use the public Umami website ID, not an API key")
    return config


def build(output, site_url, manuscript, zhuyin_review=False):
    copytree(ROOT / "assets", output / "assets", dirs_exist_ok=True)
    analytics = analytics_configuration(site_url)

    def analytics_tag(route):
        if not analytics:
            return ""
        address = escape(analytics["site_url"] + (route["path"] + "/" if route["path"] else ""))
        return (
            f'<script defer src="{prefix(route)}assets/scripts/{analytics_script}" '
            f'data-canonical-url="{address}" data-tracker-url="{escape(analytics["tracker_url"])}" '
            f'data-website-id="{escape(analytics["website_id"])}"></script>'
        )

    if analytics:
        loader = output / "assets/scripts/analytics.js"
        data = loader.read_bytes()
        analytics_script = f"analytics-{sha256(data).hexdigest()[:12]}.js"
        loader.with_name(analytics_script).write_bytes(data)

    # Use fresh URLs for pages whose previous versions may still be cached.
    script_path = output / "assets" / "scripts" / "site.js"
    script_data = script_path.read_bytes()
    script_version = sha256(script_data).hexdigest()[:12]
    published_script = f"site-{script_version}.js"
    script_path.with_name(published_script).write_bytes(script_data)
    style_dir = output / "assets" / "styles"
    font_path = output / "assets/fonts/noto-serif-tc-archive.woff"
    font_url = f"{font_path.name}?v={sha256(font_path.read_bytes()).hexdigest()[:12]}"
    published_styles = []
    for name in STYLES:
        source = style_dir / name
        data = source.read_bytes().replace(font_path.name.encode(), font_url.encode())
        published_name = f"{source.stem}-{sha256(data).hexdigest()[:12]}.css"
        (style_dir / published_name).write_bytes(data)
        published_styles.append(published_name)
    gallery_assets = {}

    for folder, filename in (
        ("styles", "gallery.css"),
        ("scripts", "gallery.js"),
    ):
        source = output / "assets" / folder / filename
        data = source.read_bytes()
        version = sha256(data).hexdigest()[:12]
        published_name = f"{source.stem}-{version}{source.suffix}"
        source.with_name(published_name).write_bytes(data)
        gallery_assets[filename] = published_name
    # Changing the collection or reader must also refresh its navigation URLs.
    edition_dependencies = script_data + "\n".join(published_styles).encode()
    route_versions = {
        key: sha256(
            (CONTENT / ROUTES[key]["content"]).read_bytes() + edition_dependencies
            + (PRONUNCIATION_FILES[key].read_bytes() if key in PRONUNCIATION_FILES else b"")
        ).hexdigest()[:12]
        for key in ("sui", "reader", "reader-yan", "letters")
    }
    route_versions["gallery"] = sha256(
        (CONTENT / ROUTES["gallery"]["content"]).read_bytes()
        + edition_dependencies
        + "\n".join(gallery_assets.values()).encode()
    ).hexdigest()[:12]
    for route_id, route in ROUTES.items():
        path = output / route["path"] / "index.html"
        if route_id == "notebook":
            notebook = read(CONTENT / route["content"])
            css, body = re.split(r"</?style>", notebook, maxsplit=2)[1:]
            write(path.with_name("notebook.css"), css)
            notebook = notebook.split("<style>", 1)[0] + metadata(route, site_url) + (
                '<link rel="stylesheet" href="notebook.css">'
                '<link rel="icon" href="../../assets/favicon.svg">' + analytics_tag(route) + body
            )
            write(path, notebook)
            continue

        def url(target, fragment=""):
            if target == route_id and fragment:
                return "#" + fragment
            destination = page_url(route, target)
            if target in route_versions:
                destination += "?v=" + route_versions[target]
            return destination + ("#" + fragment if fragment else "")

        asset_root = prefix(route) + "assets/"
        head = "\n  ".join(
            f'<link rel="stylesheet" href="{asset_root}styles/{name}">' for name in published_styles
        )
        head += f'\n  <link rel="icon" href="{asset_root}favicon.svg" type="image/svg+xml">'
        if analytics:
            head += "\n  " + analytics_tag(route)
        head += f'\n  <script defer src="{asset_root}scripts/{published_script}"></script>'
        if route_id == "gallery":
            head += f'\n  <link rel="stylesheet" href="{asset_root}styles/{gallery_assets["gallery.css"]}">'
            head += f'\n  <script defer src="{asset_root}scripts/{gallery_assets["gallery.js"]}"></script>'
        body = render_content(route_id, url, asset_root, manuscript, zhuyin_review)
        if manuscript and "<!-- manuscript -->" in read(CONTENT / route["content"]):
            path.parent.mkdir(parents=True, exist_ok=True)
            for asset in manuscript.iterdir():
                if asset.suffix in {".png", ".pdf"}:
                    (path.parent / asset.name).write_bytes(asset.read_bytes())
            body = body.replace("{{private}}/", "")
        write(path, render_document(route_id, body, url, head, site_url))

    def error_url(target):
        route = ROUTES[target]["path"]
        return (site_url or "./") + (route + "/" if route else "")

    error = f'<section class="wrap"><h1>Page unavailable</h1><p><a href="{error_url("home")}">Return home</a></p></section>'
    head = "".join(f'<link rel="stylesheet" href="{error_url("home")}assets/styles/{name}">' for name in published_styles)
    write(output / "404.html", render_document("home", error, error_url, head))
    write(output / ".nojekyll", "")
    if site_url:
        addresses = [escape(site_url + (r["path"] + "/" if r["path"] else "")) for r in ROUTES.values()]
        entries = "\n".join(f"  <url><loc>{address}</loc></url>" for address in addresses)
        write(output / "sitemap.xml", '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + entries + "\n</urlset>")
        write(output / "robots.txt", "User-agent: *\nAllow: /\nSitemap: " + site_url + "sitemap.xml")
    else:
        write(output / "robots.txt", "User-agent: *\nDisallow: /")


def data_uri(path):
    return f"data:{guess_type(path.name)[0]};base64," + b64encode(path.read_bytes()).decode()


def standalone_preview(path, manuscript, zhuyin_review=False):
    """Bundle the same pages into one offline review file."""
    def embed(match):
        kind, filename = match.groups()
        folder = manuscript if kind == "private" else ROOT / "assets"
        return data_uri(folder / filename)

    sections = []
    for name, route in ROUTES.items():
        if name == "notebook":
            notebook = read(CONTENT / route["content"])
            content = '<iframe title="Earlier reading notebook" class="preview-notebook" srcdoc="' + escape(notebook) + '"></iframe>'
        else:
            content = render_content(name, preview_url, "{{asset}}", manuscript, zhuyin_review)
            content = re.sub(r' srcset="[^"]+"', "", content)
            content = re.sub(r"\{\{(asset|private)\}\}/?([^\x22]+)", embed, content)
        sections.append(f'<template data-route="{route["path"]}" data-active="{ROUTES[route.get("parent", name)]["path"]}" data-title="{escape(route["title"])}">{content}</template>')

    css = "\n".join(read(ROOT / "assets/styles" / name) for name in STYLES)
    css = css.replace("../fonts/noto-serif-tc-archive.woff", data_uri(ROOT / "assets/fonts/noto-serif-tc-archive.woff"))
    css += "\n.preview-notebook {display:block; border:0; width:100%; min-height:85vh;}"
    script = read(ROOT / "assets/scripts/site.js")
    preview = read(ROOT / "preview.js")
    if zhuyin_review:
        starting_url = json.dumps(preview_url("reader", "yue-reader"))
        preview = f"if (!location.hash) location.hash = {starting_url};\n" + preview
    extra = "\n".join(sections) + f"\n<script>{script}\n{preview}</script>"
    initial = '<noscript><p>Enable JavaScript to navigate this standalone preview.</p></noscript>'
    write(path, render_document("home", initial, preview_url, f"<style>{css}</style>", extra=extra))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--site-url", help="Public HTTPS base address, including any repository path")
    parser.add_argument("--manuscript", type=Path, help="Private review folder with companion.html and its PDF and pages")
    parser.add_argument("--preview", type=Path, help="Write a self-contained HTML preview")
    parser.add_argument("--zhuyin-review", action="store_true", help="Include draft Yue pronunciation in a private build")
    args = parser.parse_args()
    site_url = args.site_url.rstrip("/") + "/" if args.site_url else ""
    if site_url:
        parsed = urlsplit(site_url)
        if parsed.scheme != "https" or not parsed.netloc or parsed.query or parsed.fragment:
            parser.error("--site-url must be a public HTTPS base address")
    if site_url and args.manuscript:
        parser.error("Manuscript review is available only in a private build")
    if site_url and args.zhuyin_review:
        parser.error("Draft Zhuyin is available only in a private build")

    if args.preview:
        standalone_preview(args.preview, args.manuscript, args.zhuyin_review)
    else:
        if args.output.exists() and any(args.output.iterdir()):
            parser.error("Build output must be empty. Use a fresh folder to avoid publishing stale files.")
        build(args.output, site_url, args.manuscript, args.zhuyin_review)


if __name__ == "__main__":
    main()
