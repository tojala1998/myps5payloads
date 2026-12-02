"""Refresh a Payload Manager catalog from a fixed list of publisher releases."""

import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


APPS = [
    ("prefbar", "PrefBar", "github.com/X1NONs/PrefBar", r"PrefBar[_-]v[\d.]+\.elf"),
    ("klogsrv", "klogsrv", "github.com/ps5-payload-dev/klogsrv", r"klogsrv-ps5\.elf"),
    ("nanodns", "nanoDNS", "github.com/drakmor/nanoDNS", r"nanodns\.elf"),
    ("welcomehubactivator", "WelcomeHubActivator", "github.com/ghost1372/WelcomeHubActivator", r"WelcomeHubActivator-v[\d.]+\.elf"),
    ("ps5-date-time-sync", "PS5 Date & Time Sync", "github.com/kerrdec97/ps5-date-time-sync", r"ps5-date-time-sync\.elf"),
    ("ps5upload", "PS5Upload", "github.com/phantomptr/ps5upload", r"ps5upload-[\d.]+\.elf"),
    ("playtime", "PlayTime", "github.com/ghost1372/PlayTime", r"PlayTime-v[\d.]+\.elf"),
    ("ps5-tabshifter", "TabShifter", "github.com/xvvulcanvx/PS5-TabShifter", r"TabShifter\.elf"),
    ("ftpsrv", "ftpsrv", "github.com/ps5-payload-dev/ftpsrv", r"ftpsrv-ps5\.elf"),
    ("garlic-savemgr", "Garlic Save Manager", "github.com/earthonion/garlic-savemgr", r"garlic-savemgr\.elf"),
    ("ps5-disk-space-analyzer", "PS5 Disk Space Analyzer", "github.com/igorwojda/ps5-disk-space-analyzer", r"disk-space-analyzer-v[\d.]+\.elf"),
    ("ps5-dump-forge", "PS5 Dump Forge", "github.com/quer3q/ps5-dump-forge", r"ps5-dump-forge-[\d.]+-ps5\.elf"),
    ("ps5debug-NG", "ps5debug-NG", "github.com/Pharaoh2k/ps5debug-NG", r"ps5debug-NG_v[\d.]+\.elf"),
    ("ps-patch-system", "ps-patch-system", "github.com/illusionyy/ps-patch-system", r"patch-bundle-loader-prospero\.elf"),
    ("kstuff-ng", "kstuff-ng", "github.com/EchoStretch/kstuff-ng", r"kstuff\.elf"),
    ("ShadowMountPlus", "ShadowMountPlus", "github.com/drakmor/ShadowMountPlus", r"shadowmountplus\.elf"),
    ("NeoEnabler", "NeoEnabler", "github.com/gasb07/NeoEnabler", r"neo-manager\.elf"),
]
CATALOG = Path(__file__).with_name("payloads.json")
ICONS = CATALOG.with_name("icons.json")


def fetch(url, github_api=False):
    headers = {"User-Agent": "myps5payloads-catalog"}
    token = os.getenv("GITHUB_TOKEN")
    if github_api and token:
        headers["Authorization"] = f"Bearer {token}"
    return urlopen(Request(url, headers=headers), timeout=25)


def refresh(app, previous):
    slug, name, repo, pattern = app
    host, path = repo.split("/", 1)
    github_api = host == "github.com"
    api = "https://api.github.com/repos" if github_api else f"https://{host}/api/v1/repos"
    with fetch(f"{api}/{path}/releases/latest", github_api) as response:
        release = json.load(response)
    tag = release["tag_name"]
    if (release.get("draft") or release.get("prerelease") or
            not re.fullmatch(r"v?\d+(?:\.\d+)+", tag)):
        raise ValueError(f"{slug}: expected a stable version, got {tag}")
    assets = [item for item in release["assets"] if re.fullmatch(pattern, item["name"], re.I)]
    if len(assets) != 1:
        raise ValueError(f"{slug}: expected one matching PS5 asset, got {len(assets)}")
    asset = assets[0]
    url = asset["browser_download_url"]
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != host or not parsed.path.lower().startswith(f"/{path.lower()}/releases/download/"):
        raise ValueError(f"{slug}: unexpected release download URL")
    digest = asset.get("digest") or ""
    if re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        checksum = digest.split(":", 1)[1]
    else:
        sha256 = hashlib.sha256()
        with fetch(url) as response:
            for chunk in iter(lambda: response.read(65536), b""):
                sha256.update(chunk)
        checksum = sha256.hexdigest()
    if previous:
        old_version = tuple(map(int, previous["version"].lstrip("v").split(".")))
        version = tuple(map(int, tag.lstrip("v").split(".")))
        if version < old_version:
            raise ValueError(f"{slug}: publisher's latest version moved back to {tag}")
        if version == old_version and checksum != previous["checksum"]:
            raise ValueError(f"{slug}: published asset changed without a version bump")
    return {
        "id": slug, "name": name, "filename": asset["name"], "url": url,
        "source": f"https://{repo}/releases", "version": tag, "category": "Utilities & Tools",
        "checksum": checksum,
    }


def main():
    existing = json.loads(CATALOG.read_text(encoding="utf-8")) if CATALOG.exists() else {}
    previous = {entry["id"]: entry for entry in existing.get("payloads", [])}
    payloads = [refresh(app, previous.get(app[0])) for app in APPS]
    icons = json.loads(ICONS.read_text(encoding="utf-8"))["icons"]
    for entry in payloads:
        if entry["id"] in icons:
            entry["icon_key"] = entry["id"]
    output = {"name": "My PS5 Utilities", "icons_url": ICONS.name, "payloads": payloads}
    candidate = CATALOG.with_suffix(".tmp")
    candidate.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    candidate.replace(CATALOG)
    for entry in payloads:
        print(entry["id"], entry["version"])


if __name__ == "__main__":
    main()
