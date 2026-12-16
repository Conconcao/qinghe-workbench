"""Check, refresh the offline cache ID, or package the seven deployable files."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ICONS = {"icon-192.png": 192, "icon-512.png": 512,
         "icon-maskable-512.png": 512, "apple-touch-icon.png": 180}
FILES = ("index.html", "manifest.webmanifest", *ICONS, "sw.js")
VERSION = re.compile(rb"^const VERSION = '[^']+';", re.M)
# Keep the original builder's placeholder so an unchanged app retains its cache.
PLACEHOLDER = b"const VERSION = '20261215.1';"
HEADING = re.compile(r"^## (v(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)) · (\d{4}-\d{2}-\d{2})$", re.M)


def require(ok, help_text):
    if not ok:
        raise SystemExit(help_text)


def notes(expected):
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    releases = list(HEADING.finditer(text))
    require(releases, "Missing changelog heading: ## v1.0.0 · YYYY-MM-DD")
    versions = [tuple(map(int, h[1][1:].split("."))) for h in releases]
    require(versions == sorted(set(versions), reverse=True), "Order releases newest first, without duplicate versions")
    first = releases[0]
    require(not expected or expected == first[1], "Requested version does not match CHANGELOG.md")
    message = text[first.end():].split("\n## ", 1)[0].strip()
    require(message, "Release notes are empty")
    return first[1], date.fromisoformat(first[2]), message


def application(prepare, tag):
    files = {}
    for name in FILES:
        path = ROOT / name
        require(path.is_file() and not path.is_symlink(), "Missing or linked file: " + name)
        files[name] = path.read_bytes()
    manifest = json.loads(files["manifest.webmanifest"])
    require(manifest["start_url"] == "./index.html" and manifest["scope"] == "./", "Review PWA start URL and scope")
    require({i["src"].removeprefix("./") for i in manifest["icons"]} ==
            set(ICONS) - {"apple-touch-icon.png"}, "Incomplete icon list")
    for item in manifest["icons"]:
        side = ICONS.get(item["src"].removeprefix("./"))
        require(side and item["sizes"] == f"{side}x{side}", "Check manifest icons")
    for name, side in ICONS.items():
        data = files[name]
        require(data.startswith(b"\x89PNG\r\n\x1a\n") and unpack(">II", data[16:24]) == (side, side), "Bad icon: " + name)
    html = files["index.html"].decode()
    # Show the release ID on the install and sync panels so both devices can be checked.
    stamped, count = re.subn(r"^const workbenchVersion='[^']+';", f"const workbenchVersion='{tag}';",
                             html, flags=re.M)
    require(count == 1, "Expected one workbenchVersion in index.html")
    if stamped != html:
        require(prepare, "Version differs from CHANGELOG.md. Run python tools/release.py prepare")
        html = stamped
        files["index.html"] = html.encode()
        (ROOT / "index.html").write_bytes(files["index.html"])
        print("Updated workbenchVersion in index.html")
    require('name="application-name" content="个人工作台"' in html and
            "const workspaceSections=[" in html, "Page no longer matches the offline installation check")
    require(not re.search(r'<script\b[^>]*\bsrc\s*=', html, re.I), "Keep the HTML usable without external scripts")
    secrets = re.compile(r'(?i)(?:-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:github_pat_|ghp_)[\w]{20,}|'
                         r'workbench-[a-f0-9]{32}\.json|"(?:refresh_token|access_token|client_secret)"\s*:|'
                         r'[A-Z]:\\Users\\|/Users/[^/]+/|[?&]tempauth=[a-z0-9._~-]{12,})')
    for name in ("index.html", "manifest.webmanifest", "sw.js"):
        require(not secrets.search(files[name].decode()), "Potential personal data or credentials in " + name)
    worker = files["sw.js"]
    normalized, count = VERSION.subn(PLACEHOLDER, worker)
    require(count == 1, "Expected one VERSION constant in sw.js")
    digest = sha256()
    for name in FILES[:-1]:
        digest.update(files[name])
    digest.update(normalized)
    stamp = digest.hexdigest()[:16]
    updated = VERSION.sub(f"const VERSION = '{stamp}';".encode(), worker)
    if worker != updated:
        require(prepare, "Stale offline version. Run python tools/release.py prepare and commit sw.js")
        (ROOT / "sw.js").write_bytes(updated)
        files["sw.js"] = updated
        print("Updated sw.js")
    print(f"Verified {len(files)} app files, offline version {stamp}")
    return files


def documentation(files):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    html = files["index.html"].decode()
    sections = html.split("const workspaceSections=[", 1)[1].split("];", 1)[0]
    routes = {f"{area}/{app}" for area, items in re.findall(r"id:'(\w+)'.*?modules:\[([^\]]*)\]", sections)
              for app in re.findall(r"'(\w+)'", items)}
    linked = set(re.findall(r'/#([\w-]+/[\w-]+)\)', readme))
    require(routes and routes == linked, "Update README module links: " + str(sorted(routes ^ linked)))
    for doc in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]:
        text = doc.read_text(encoding="utf-8")
        for target in re.findall(r'(?:\]\(|(?:src|href)=")([^"\s)]+)', text):
            path = target.split("#", 1)[0]
            if path and not path.startswith(("https://", "http://127.0.0.1:")):
                file = (doc.parent / path).resolve()
                require(file.is_relative_to(ROOT) and file.is_file(), f"{doc.name}: invalid link {target}")
    print(f"Verified README links for {len(routes)} modules and local documentation files")


def package(files, day, message):
    dest = ROOT / "dist"
    dest.mkdir(exist_ok=True)
    archive = dest / "qinghe-workbench.zip"
    with ZipFile(archive, "w") as z:
        for name, body in files.items():
            info = ZipInfo(name, (day.year, day.month, day.day, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, body, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as z:
        require(tuple(z.namelist()) == FILES and all(z.read(k) == files[k] for k in FILES), "Package verification failed")
    standalone = dest / "index.html"
    standalone.write_bytes(files["index.html"])
    checksums = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in (standalone, archive))
    (dest / "SHA256SUMS.txt").write_bytes(checksums.encode())
    (dest / "release-notes.md").write_bytes((message + "\n").encode())
    print("Verified dist/qinghe-workbench.zip, index.html and SHA256SUMS.txt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "prepare", "package"))
    parser.add_argument("--version", help="Require this version at the top of CHANGELOG.md")
    args = parser.parse_args()
    tag, day, message = notes(args.version)
    print("Latest version:", tag)
    files = application(args.action == "prepare", tag)
    documentation(files)
    if args.action == "package":
        package(files, day, message)


if __name__ == "__main__":
    main()
