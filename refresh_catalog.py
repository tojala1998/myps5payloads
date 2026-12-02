
"""Refresh a Payload Manager catalog from a fixed list of publisher releases."""

import hashlib
import json
import os
import sys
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
    ("neoenabler", "NeoEnabler", "github.com/gasb07/NeoEnabler", r"neo-manager\.elf"),
    ("shadowmountplus", "ShadowMountPlus", "github.com/drakmor/ShadowMountPlus", r"shadowmountplus\.elf"),
    ("kstuff-ng", "Kstuff-NG", "github.com/EchoStretch/kstuff-ng", r"kstuff\.elf"),
    ("ps-patch-system", "PS Patch System", "github.com/illusionyy/ps-patch-system", r"patch-bundle-loader-prospero\.elf"),
    ("ps5debug-ng", "PS5Debug-NG", "github.com/Pharaoh2k/ps5debug-NG", r"ps5debug-NG_v[\d.]+\.elf"),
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
    """Normalize dotted versions, beta versions, and numeric build IDs."""

    tag = tag.strip().lower()

    match = re.fullmatch(
        r"v?(\d+(?:\.\d+)*)(?:[-_.]?(alpha|a|beta|b|rc)[-_.]?(\d*))?",
        tag,
    )

    if not match:
        raise ValueError(f"Unsupported version format: {tag}")

    numbers = list(map(int, match.group(1).split(".")))

    # Treat versions such as 1.0 and 1.0.0 as equivalent.
    while len(numbers) > 1 and numbers[-1] == 0:
        numbers.pop()

    stage = match.group(2)
    stage_number = int(match.group(3) or 0)

    stage_order = {
        "alpha": 0,
        "a": 0,
        "beta": 1,
        "b": 1,
        "rc": 2,
        None: 3,
    }

    return (
        tuple(numbers),
        stage_order[stage],
        stage_number,
    )


def refresh(app, previous):
    slug, name, repo, pattern = app
    host, path = repo.split("/", 1)

    github_api = host == "github.com"

    api = (
        "https://api.github.com/repos"
        if github_api
        else f"https://{host}/api/v1/repos"
    )

    with fetch(
        f"{api}/{path}/releases/latest",
        github_api,
    ) as response:
        release = json.load(response)

    tag = release["tag_name"]

    # Exclude drafts and releases explicitly marked as prereleases.
    if release.get("draft") or release.get("prerelease"):
        raise ValueError(
            f"{slug}: release {tag} is a draft or prerelease"
        )

    # Accept dotted versions, beta-suffixed tags, and numeric build IDs.
    version = version_key(tag)

    assets = [
        item
        for item in release["assets"]
        if re.fullmatch(pattern, item["name"], re.I)
    ]

    if len(assets) != 1:
        raise ValueError(
            f"{slug}: expected one matching PS5 asset, "
            f"got {len(assets)}"
        )

    asset = assets[0]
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

    # Prefer the publisher's GitHub SHA-256 asset digest.
    digest = asset.get("digest") or ""

    if re.fullmatch(r"sha256:[a-fA-F0-9]{64}", digest):
        checksum = digest.split(":", 1)[1].lower()
    else:
        # Download and calculate SHA-256 if no digest is available.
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

    print(f"Checking {len(APPS)} payloads...\n")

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
                # Never publish an incomplete catalog when
                # a new payload cannot be retrieved.
                raise RuntimeError(
                    f"{slug}: no existing catalog entry "
                    f"available; catalog left unchanged"
                ) from error

            # Preserve the existing entry if refresh fails.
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
        # Atomically replace the catalog only after processing.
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
