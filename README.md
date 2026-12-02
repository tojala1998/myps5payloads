# My PS5 Payloads

In Payload Manager, open **Settings → Manage Sources → Add Source** and paste the raw URL for `payloads.json`.

```text
https://raw.githubusercontent.com/tojala1998/myps5payloads/main/payloads.json
```

The catalog links to the publishers' stable release files. GitHub Actions checks those releases daily and commits an updated catalog when versions change. Use **Actions → Refresh app catalog → Run workflow** for an immediate check. If an expected binary is missing, a version moves backward, or a same-version binary changes, the run fails and keeps the last published catalog.

Payload Manager tracks the source used to install each copy. Install a catalog copy once to receive updates from this source. Updating the catalog itself does not install or start anything on the console.

Catalog icons come from the [PLDMGR mirror](https://github.com/itsPLK/ps5-payloads-mirror) and [RDX-Sci01](https://github.com/RDX-Sci01/PLDMGR_JSON). PlayTime uses a clock icon created for this catalog.

See the [read-only payload status page](docs/payload-status.md) for daily publisher version checks.

The dashboard inventory also includes ps5debug-NG, ps-patch-system, kstuff-ng, ShadowMountPlus, neo manager, VI Patch L3+Circle, LeonidaAutoload, and gtav menu daemon. Those entries are outside the automatic feed.
