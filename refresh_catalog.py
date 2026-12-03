
"""Refresh a Payload Manager catalog, including experimental releases."""

import hashlib
import json
import os
import sys
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


# Allow versioned filenames with alpha, beta, RC, and test suffixes.
ASSET_VERSION = r"\d+(?:\.\d+)*(?:[-_.]?[a-z][a-z0-9._-]*)?"

APPS = [
    ("prefbar", "PrefBar", "github.com/X1NONs/PrefBar", rf"PrefBar[_-]v{ASSET_VERSION}\.elf"),
    ("klogsrv", "klogsrv", "github.com/ps5-payload-dev/klogsrv", r"klogsrv-ps5\.elf"),
    ("nanodns", "nanoDNS", "github.com/drakmor/nanoDNS", r"nanodns\.elf"),
    ("welcomehubactivator", "WelcomeHubActivator", "github.com/ghost1372/WelcomeHubActivator", rf"WelcomeHubActivator-v{ASSET_VERSION}\.elf"),
    ("ps5-date-time-sync", "PS5 Date & Time Sync", "github.com/kerrdec97/ps5-date-time-sync", r"ps5-date-time-sync\.elf"),
    ("ps5upload", "PS5Upload", "github.com/phantomptr/ps5upload", rf"ps5upload-{ASSET_VERSION}\.elf"),
    ("playtime", "PlayTime", "github.com/ghost1372/PlayTime", rf"PlayTime-v{ASSET_VERSION}\.elf"),
    ("ps5-tabshifter", "TabShifter", "github.com/xvvulcanvx/PS5-TabShifter", r"TabShifter\.elf"),
    ("ftpsrv", "ftpsrv", "github.com/ps5-payload-dev/ftpsrv", r"ftpsrv-ps5\.elf"),
    ("garlic-savemgr", "Garlic Save Manager", "github.com/earthonion/garlic-savemgr", r"garlic-savemgr\.elf"),
    ("ps5-disk-space-analyzer", "PS5 Disk Space Analyzer", "github.com/igorwojda/ps5-disk-space-analyzer", rf"disk-space-analyzer-v{ASSET_VERSION}\.elf"),
    ("ps5-dump-forge", "PS5 Dump Forge", "github.com/quer3q/ps5-dump-forge", rf"ps5-dump-forge-{ASSET_VERSION}-ps5\.elf"),
    ("neoenabler", "NeoEnabler", "github.com/gasb07/NeoEnabler", r"neo-manager\.elf"),
    ("shadowmountplus", "ShadowMountPlus", "github.com/drakmor/shadowMountPlus", r"shadowmountplus\.elf"),
    ("kstuff-ng", "Kstuff-NG", "github.com/EchoStretch/kstuff-ng", r"kstuff\.elf"),
    ("ps-patch-system", "PS Patch System", "github.com/illusionyy/ps-patch-system", r"patch-bundle-loader-prospero\.elf"),
    ("ps5debug-ng", "PS5Debug-NG", "github.com/Pharaoh2k/ps5debug-NG", rf"ps5debug-NG_v{ASSET_VERSION}\.elf"),
    ("leonida-autoloader", "Leonida Autoloader", "github.com/tojala1998/OpenLeonidaLoader", r"LeonidaAutoload\.elf"),
    ("vi-patch-leonida", "VI-Patch for Leonida", "github.com/tojala1998/VI-Patch-Leonida", r"vi-patch\.elf"),
    ("ps5-web-browser-fullscreen", "PS5 Web Browser Fullscreen", "github.com/owendswang/ps5-web-browser-fullscreen", rf"web-browser-fullscreen-v{ASSET_VERSION}\.elf"),
    ("ps5-web-browser-restore", "PS5 Web Browser Restore", "github.com/owendswang/ps5-web-browser-fullscreen", rf"web-browser-restore-v{ASSET_VERSION}\.elf"),
]

CATALOG = Path(__file__).with_name("payloads.json")
ICONS = CATALOG.with_name("icons.json")


def fetch(url, github_api=False):
    headers = {
        "User-Agent": "myps5payloads-catalog",
    }

    if github_api:
        headers["Accept"] = "application/vnd.github+json"

        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"

    return urlopen(
        Request(url, headers=headers),
        timeout=25,
    )


def version_key(tag):
    """Normalize stable, experimental, custom, and numeric build versions."""

    tag = tag.strip().lower()

    match = re.fullmatch(
        r"v?(\d+(?:\.\d+)*)"
        r"(?:[-_.]?"
        r"(leonida-circle|autoload|experimental|nightly|canary|preview|alpha|beta|test|dev|pre|rc|a|b)"
        r"[-_.]?(\d*)"
        r"([a-z]*))?"
        r"(?:\+[a-z0-9.-]+)?",
        tag,
    )

    if not match:
        raise ValueError(f"Unsupported version format: {tag}")

    numbers = list(map(int, match.group(1).split(".")))

    while len(numbers) > 1 and numbers[-1] == 0:
        numbers.pop()

    stage = match.group(2)
    stage_number = int(match.group(3) or 0)
    stage_suffix = match.group(4) or ""

    stage_order = {
        "dev": 0,
        "nightly": 0,
        "canary": 0,
        "experimental": 0,
        "test": 0,
        "alpha": 1,
        "a": 1,
        "preview": 2,
        "pre": 2,
        "beta": 2,
        "b": 2,
        "rc": 3,
        "autoload": 3,
        "leonida-circle": 3,
        None: 4,
    }

    return (
        tuple(numbers),
        stage_order[stage],
        stage_number,
        stage_suffix,
    )


def select_release(api, path, pattern, slug, github_api):
    """Find the highest published version with a matching asset."""

    candidates = []
    page = 1

    while True:
        with fetch(
            f"{api}/{path}/releases?per_page=100&page={page}",
            github_api,
        ) as response:
            releases = json.load(response)

        if not isinstance(releases, list):
            raise ValueError(
                f"{slug}: unexpected releases response"
            )

        if not releases:
            break

        for release in releases:

            # Include prereleases, but never unpublished drafts.
            if release.get("draft"):
                continue

            tag = release.get("tag_name", "")

            assets = [
                item
                for item in release.get("assets", [])
                if re.fullmatch(pattern, item["name"], re.I)
            ]

            if not assets:
                continue

            try:
                version = version_key(tag)

            except ValueError:
                print(
                    f"[SKIPPED] {slug}: unsupported tag {tag}",
                    file=sys.stderr,
                )
                continue

            candidates.append(
                (
                    version,
                    release.get("published_at") or "",
                    release.get("id", 0),
                    release,
                    assets,
                )
            )

        if len(releases) < 100:
            break

        page += 1

    if not candidates:
        raise ValueError(
            f"{slug}: no compatible published release found"
        )

    _, _, _, release, assets = max(
        candidates,
        key=lambda item: (item[0], item[1], item[2]),
    )

    if len(assets) != 1:
        raise ValueError(
            f"{slug}: expected one matching PS5 asset "
            f"in {release['tag_name']}, got {len(assets)}"
        )

    return release, assets[0]


def refresh(app, previous):
    slug, name, repo, pattern = app
    host, path = repo.split("/", 1)

    github_api = host == "github.com"

    api = (
        "https://api.github.com/repos"
        if github_api
        else f"https://{host}/api/v1/repos"
    )

    release, asset = select_release(
        api,
        path,
        pattern,
        slug,
        github_api,
    )

    tag = release["tag_name"]
    version = version_key(tag)

    url = asset["browser_download_url"]
    parsed = urlsplit(url)

    if (
        parsed.scheme != "https"
        or parsed.netloc != host
        or not parsed.path.lower().startswith(
            f"/{path.lower()}/releases/download/"
        )
    ):
        raise ValueError(
            f"{slug}: unexpected release download URL"
        )

    # Prefer GitHub's published SHA-256 asset digest.
    digest = asset.get("digest") or ""

    if re.fullmatch(r"sha256:[a-fA-F0-9]{64}", digest):
        checksum = digest.split(":", 1)[1].lower()

    else:
        # Calculate the checksum if GitHub has no digest.
        sha256 = hashlib.sha256()

        with fetch(url) as response:
            for chunk in iter(
                lambda: response.read(65536),
                b"",
            ):
                sha256.update(chunk)

        checksum = sha256.hexdigest()

    if previous:
        old_version = version_key(previous["version"])

        # Prevent automatic downgrades.
        if version < old_version:
            raise ValueError(
                f"{slug}: publisher's latest version moved "
                f"back to {tag}"
            )

        # Reject changed binaries without a version bump.
        if (
            version == old_version
            and checksum != previous["checksum"].lower()
        ):
            raise ValueError(
                f"{slug}: published asset changed "
                f"without a version bump"
            )

    if release.get("prerelease"):
        print(f"[PRERELEASE] {slug}: {tag}")

    return {
        "id": slug,
        "name": name,
        "filename": asset["name"],
        "url": url,
        "source": f"https://{repo}/releases",
        "version": tag,
        "category": "Utilities & Tools",
        "checksum": checksum,
    }


def main():
    existing = (
        json.loads(CATALOG.read_text(encoding="utf-8"))
        if CATALOG.exists()
        else {}
    )

    previous = {
        entry["id"]: entry
        for entry in existing.get("payloads", [])
    }

    icons = json.loads(
        ICONS.read_text(encoding="utf-8")
    )["icons"]

    payloads = []
    updated = 0
    unchanged = 0
    failed = 0

    print(f"Checking {len(APPS)} payloads...")
    print("Prereleases and experimental builds enabled.\n")

    for app in APPS:
        slug = app[0]
        old_entry = previous.get(slug)

        try:
            entry = refresh(app, old_entry)

            if old_entry is None:
                updated += 1
                print(
                    f"[NEW] {slug}: "
                    f"{entry['version']}"
                )

            elif version_key(entry["version"]) != version_key(
                old_entry["version"]
            ):
                updated += 1
                print(
                    f"[UPDATED] {slug}: "
                    f"{old_entry['version']} -> "
                    f"{entry['version']}"
                )

            else:
                unchanged += 1
                print(
                    f"[UNCHANGED] {slug}: "
                    f"{entry['version']}"
                )

        except Exception as error:
            failed += 1

            print(
                f"[WARNING] {slug}: {error}",
                file=sys.stderr,
            )

            if old_entry is None:
                raise RuntimeError(
                    f"{slug}: no existing catalog entry "
                    f"available; catalog left unchanged"
                ) from error

            entry = dict(old_entry)

            print(
                f"[RETAINED] {slug}: "
                f"{entry['version']}"
            )

        # Keep icon references synchronized with icons.json.
        if entry["id"] in icons:
            entry["icon_key"] = entry["id"]
        else:
            entry.pop("icon_key", None)

        payloads.append(entry)

    output = {
        "name": "My PS5 Utilities",
        "icons_url": ICONS.name,
        "payloads": payloads,
    }

    output_text = json.dumps(output, indent=2) + "\n"

    # Avoid rewriting the catalog when nothing has changed.
    if (
        CATALOG.exists()
        and CATALOG.read_text(encoding="utf-8") == output_text
    ):
        print("\nCatalog is already up to date.")

    else:
        # Atomically replace the catalog after processing.
        candidate = CATALOG.with_suffix(".tmp")

        candidate.write_text(
            output_text,
            encoding="utf-8",
        )

        candidate.replace(CATALOG)

        print("\nCatalog saved successfully.")

    print("\nRefresh summary:")
    print(f"  Total payloads: {len(payloads)}")
    print(f"  Updated or new: {updated}")
    print(f"  Unchanged:      {unchanged}")
    print(f"  Failed checks:  {failed}")


if __name__ == "__main__":
    main()
