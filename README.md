# My PS5 Payloads

In Payload Manager, open **Settings → Manage Sources → Add Source** and paste the raw URL for `payloads.json`.

```text
https://raw.githubusercontent.com/tojala1998/myps5payloads/main/payloads.json
```

## Automatic Updates

GitHub Actions checks publisher releases daily at **3:00 AM Eastern Time**, including stable, alpha, beta, release candidate, and supported experimental releases.

The catalog prioritizes the most recently published release with a matching payload binary, regardless of version naming conventions, and automatically commits changes.

Use **Actions → Refresh app catalog → Run workflow** for an immediate check.

## Integrity and Reliability

- SHA-256 checksums are obtained from GitHub release metadata or calculated directly from downloaded binaries.
- Automatic version downgrades are prevented.
- Binary changes without a version bump are rejected.
- Failed payload checks retain their previous catalog entries when available, allowing other payloads to continue updating.
- Draft releases are excluded.

## Installation and Updates

Payload Manager tracks the source used to install each copy. Install a catalog copy once to receive updates from this source.

Updating the catalog itself does not install or start anything on the console.

## Icon Credits

Catalog icons come from the [PLDMGR mirror](https://github.com/itsPLK/ps5-payloads-mirror) and [RDX-Sci01](https://github.com/RDX-Sci01/PLDMGR_JSON).

PlayTime uses a clock icon created for this catalog.
