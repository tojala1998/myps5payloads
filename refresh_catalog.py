
"""Refresh a Payload Manager catalog using release publication dates."""

import hashlib
import json
import os
import sys
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen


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
    ("ps5-webkit-autoloader", "PS5 WebKit Autoloader", "github.com/itsPLK/ps5-webkit-autoloader", rf"webkit-autoloader-installer_v{ASSET_VERSION}\.elf"),
    # Releases also ship nexHEN-PS4.elf and nexHEN-PS4.bin; fullmatch on the name keeps only the PS5 payload.
    ("nexhen", "nexHEN", "github.com/ItsJokerZz/nexHEN", r"nexHEN-PS5\.elf"),
    ("lgwake", "lgwake", "github.com/tojala1998/ps5-lgwake", r"lgwake\.elf"),
    ("restwatch", "restwatch", "github.com/tojala1998/ps5-restwatch", r"restwatch\.elf"),
    ("ps5-discord-ng", "ps5-discord-ng", "github.com/geodox/ps5-discord-ng", r"ps5-discord-ng\.elf"),
    ("ps5-patchdl", "PatchDL", "github.com/knutwurst/ps5-patchdl", rf"patchdl_{ASSET_VERSION}\.elf"),
    ("hearbridge-ps5", "HearBridge", "github.com/X-F1REBALL-X/HearBridge-PS5", rf"HearBridge-{ASSET_VERSION}\.elf"),
]

DESCRIPTIONS = {
    "ps5-patchdl": (
        "Downloads and installs official game updates from Sony's servers, controlled from a web page the PS5 serves. After sending it, open the address in the console "
        "notification (port 12880, for example http://<ps5-ip>:12880/) on a phone or computer. Firmware 1.00-13.60."
    ),
    "hearbridge-ps5": (
        "Plays PS5 game and system audio on Bluetooth headphones, using the console chip or a USB Bluetooth dongle (Realtek RTL8761BU or CSR8510). A dongle is recommended for "
        "gaming so the controller keeps its own radio. After sending it, open http://<ps5-ip>:6767 or the HearBridge tile and pair your headset in Settings."
    ),
    "ps5-discord-ng": (
        "Discord voice chat (Game Base) and 1080p60 Go Live on PS5 firmware 11.00-13.60, no PSN account needed. Offline-activate and fake-sign-in the PS5 user first, "
        "or Game Base stays hidden. On first run open http://<ps5-ip>:8099 and sign in with the QR code. Details: https://github.com/geodox/ps5-discord-ng"
    ),
    "lgwake": (
        "Does nothing by itself: download config.ini from https://github.com/tojala1998/ps5-lgwake/releases, set your TV's IP in it and put it at /data/lgwake/"
        "config.ini on the PS5. Wakes an LG webOS TV and switches its input when the PS5 resumes from rest mode (no HDMI-CEC; turn HDMI Device Link off)."
    ),
    "restwatch": (
        "Requires klogsrv and ftpsrv running on the PS5. Crash-survivable log for investigating rest-mode crashes: writes the system log, a heartbeat and rest/"
        "wake gap markers to /data/restwatch with fsync. After a crash, re-jailbreak and pull it with tools/pull_restwatch.py from https://github.com/tojala1998/ps5-restwatch."
    ),
}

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


def publication_key(release):
    """Sort releases by publication date, then release ID."""

    published = release.get("published_at")

    if not published:
        raise ValueError("Release has no publication date")

    return (
        datetime.fromisoformat(
            published.replace("Z", "+00:00")
        ),
        release.get("id", 0),
    )


def version_tokens(version):
    """Split a version the way Payload Manager does."""

    text = version.strip()

    if text[:1] in ("v", "V"):
        text = text[1:].strip()

    return re.findall(r"[0-9]+|[A-Za-z]+", text)


def compare_versions(a, b):
    """Port of Payload Manager's update comparison (src/update_rules.c).

    Returns 1 if a is newer, -1 if older, 0 if equal. The last_update
    tie-breaker is omitted because this catalog does not publish it.
    """

    if not a and not b:
        return 0
    if not a:
        return -1
    if not b:
        return 1

    tokens_a = version_tokens(a)
    tokens_b = version_tokens(b)

    if not tokens_a and not tokens_b:
        return 0
    if not tokens_a:
        return -1
    if not tokens_b:
        return 1

    for index in range(max(len(tokens_a), len(tokens_b))):

        # A trailing number is a sub-version (newer);
        # trailing letters are a pre-release (older).
        if index >= len(tokens_a):
            return -1 if tokens_b[index].isdigit() else 1
        if index >= len(tokens_b):
            return 1 if tokens_a[index].isdigit() else -1

        x = tokens_a[index]
        y = tokens_b[index]

        if x.isdigit() != y.isdigit():
            return 1 if x.isdigit() else -1

        if x.isdigit():
            x, y = int(x), int(y)
        else:
            x, y = x.lower(), y.lower()

        if x != y:
            return 1 if x > y else -1

    return 0


def release_tag(entry):
    """Read the release tag from a catalog entry's download URL."""

    path = urlsplit(entry["url"]).path
    marker = "/releases/download/"

    if marker in path:
        return unquote(path.split(marker, 1)[1].rsplit("/", 1)[0])

    return entry["version"]


def publication_stamp(release):
    """UTC publication time as YYYYMMDDHHMM."""

    return (
        publication_key(release)[0]
        .astimezone(timezone.utc)
        .strftime("%Y%m%d%H%M")
    )


def catalog_version(slug, tag, release, previous):
    """Choose a version string Payload Manager will offer as an update.

    The newest published release always wins. Payload Manager compares
    version strings instead of dates, so a newer release whose tag sorts
    lower (such as v0.5b-quiet after v0.5b) is published with its UTC
    publication time in front: 202612072050-v0.5b-quiet. The tag stays at
    the end, which is the part the dashboard shows on payload cards.
    """

    if previous is None:
        return tag

    # Same release as before: keep whatever version it was published under.
    if tag == release_tag(previous):
        return previous["version"]

    if compare_versions(tag, previous["version"]) > 0:
        return tag

    version = f"{publication_stamp(release)}-{tag}"

    # Only reachable when the catalog's release was deleted and an older
    # one remains: list it so new installs work; installed copies stay put.
    if compare_versions(version, previous["version"]) <= 0:
        print(f"[ROLLBACK] {slug}: {previous['version']} -> {version}")
        return version

    print(f"[ORDERED] {slug}: {tag} published as {version}")

    return version


def select_release(api, path, pattern, slug, github_api, previous):
    """Find the newest published release containing the expected asset."""

    candidates = []
    previous_release = None
    previous_tag = release_tag(previous) if previous else None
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

            # Include all published releases, including prereleases.
            # Never include unpublished drafts.
            if release.get("draft") or not release.get("published_at"):
                continue

            tag = release.get("tag_name", "")

            if not tag:
                continue

            # Locate the existing release for downgrade protection.
            if previous and tag == previous_tag:
                previous_release = release

            assets = [
                item
                for item in release.get("assets", [])
                if re.fullmatch(pattern, item["name"], re.I)
            ]

            if not assets:
                continue

            candidates.append(
                (
                    publication_key(release),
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

    _, release, assets = max(
        candidates,
        key=lambda item: item[0],
    )

    if len(assets) != 1:
        raise ValueError(
            f"{slug}: expected one matching PS5 asset "
            f"in {release['tag_name']}, got {len(assets)}"
        )

    # Prevent chronological downgrades.
    if previous:

        if previous_release is None:

            # The publisher deleted the release in the catalog, so its
            # download link is dead: use the newest release that remains.
            print(
                f"[REPLACED] {slug}: previous release "
                f"{previous_tag} was deleted"
            )

        elif publication_key(release) < publication_key(previous_release):
            raise ValueError(
                f"{slug}: selected release is older than "
                f"the existing release"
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
        previous,
    )

    tag = release["tag_name"]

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
        # Calculate SHA-256 if GitHub has no published digest.
        sha256 = hashlib.sha256()

        with fetch(url) as response:
            for chunk in iter(
                lambda: response.read(65536),
                b"",
            ):
                sha256.update(chunk)

        checksum = sha256.hexdigest()

    # Reject changed binaries under the same release tag.
    if previous:
        if (
            tag == release_tag(previous)
            and checksum != previous["checksum"].lower()
        ):
            raise ValueError(
                f"{slug}: published asset changed "
                f"without a release tag change"
            )

    if release.get("prerelease"):
        print(f"[PRERELEASE] {slug}: {tag}")

    return {
        "id": slug,
        "name": name,
        "filename": asset["name"],
        "url": url,
        "source": f"https://{repo}/releases",
        "version": catalog_version(slug, tag, release, previous),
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
    print("Release selection: newest publication date.")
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

            elif entry["version"] != old_entry["version"]:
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

        if entry["id"] in DESCRIPTIONS:
            entry["description"] = DESCRIPTIONS[entry["id"]]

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
