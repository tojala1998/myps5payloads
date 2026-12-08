# My PS5 Payloads

In Payload Manager, open **Settings → Manage Sources → Add Source** and paste the raw URL for `payloads.json`.

```text
https://raw.githubusercontent.com/tojala1998/myps5payloads/main/payloads.json
```

## Automatic Updates

GitHub Actions checks publisher releases daily at **3:00 AM Eastern Time**, including stable, alpha, beta, release candidate, and supported experimental releases.

The catalog prioritizes the most recently published release with a matching payload binary, regardless of version naming conventions, and automatically commits changes.

Payload Manager decides what counts as an update by comparing version strings, not dates. When a newer release's tag would sort below the version already in the catalog (for example `v0.5b-quiet` after `v0.5b`, where the trailing word reads as a pre-release), the catalog publishes it with its UTC publication time in front, such as `202612072050-v0.5b-quiet`, so Payload Manager still offers it as the update. The tag stays at the end, which is the part shown on payload cards; normal version bumps are published unchanged.

Use **Actions → Refresh app catalog → Run workflow** for an immediate check.

## Integrity and Reliability

- SHA-256 checksums are obtained from GitHub release metadata or calculated directly from downloaded binaries.
- Automatic version downgrades are prevented. If a publisher deletes the release listed in the catalog, its download link stops working, so the catalog moves to the newest release that remains.
- Binary changes without a version bump are rejected.
- Failed payload checks retain their previous catalog entries when available, allowing other payloads to continue updating.
- Draft releases are excluded.

## Installation and Updates

Payload Manager tracks the source used to install each copy. Install a catalog copy once to receive updates from this source.

Updating the catalog itself does not install or start anything on the console.

## Icon Credits

Catalog icons come from the [PLDMGR mirror](https://github.com/itsPLK/ps5-payloads-mirror) and [RDX-Sci01](https://github.com/RDX-Sci01/PLDMGR_JSON).

PlayTime uses a clock icon created for this catalog.
