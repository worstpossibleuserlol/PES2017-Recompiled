# User-created game patch packs

PES 2017 Recompiled includes a small **asset-only patch manager**. It accepts a ZIP the player supplies, validates the manifest and SHA-256 of every payload, stages all files before touching the game folder, makes backups of originals, and allows one active pack to be rolled back from Settings → Files → Manage data patches.

## ZIP format

Put a `patch.json` file at the ZIP root. List each payload by its path inside the ZIP, its destination path relative to the installed game folder, and its SHA-256:

```json
{
  "format": 1,
  "name": "Example asset patch",
  "version": "1.0",
  "files": [
    {
      "source": "payload/example.cpk",
      "target": "Data/example.cpk",
      "sha256": "<64-character SHA-256 of payload/example.cpk>",
      "baseSha256": "<64-character SHA-256 of the existing Data/example.cpk>"
    }
  ]
}
```

Replace the placeholders with actual lowercase SHA-256 digests. `sha256` protects the payload in the ZIP; `baseSha256` must match the existing destination file before it can be replaced. For a new file that does not already exist, set `baseSha256` to `"absent"`. The archive must contain the exact payload at the declared `source` path.

## Safety rules

- One active pack at a time. Restore it before applying another pack.
- Up to 128 files, 128 MB per file, 512 MB total uncompressed data and 256 MB compressed ZIP.
- Targets must be relative paths that remain inside the selected game folder. Traversal, absolute paths and duplicate targets are rejected.
- Only known game data and asset extensions are accepted. Executables, shared libraries, Android packages and `default.xex` are blocked.
- Payload hashes and destination base-file hashes are checked before any backup or replacement begins. A pack built for a different installed asset revision is rejected instead of silently overwriting it. The patch journal is kept in app-private storage.
- **Check patch integrity** hashes the currently installed files against the payload digests recorded in the journal and reports modified or missing targets.
- Restore validates every target before changing any file. If a target still exists but its contents no longer match the applied payload digest, restore stops before restoring anything, preventing it from overwriting later user edits. Missing targets are recoverable: original files are restored from backup, while missing files that the pack newly created are simply left absent.
- During automatic rollback of a failed installation, the manager uses its internal rollback path so partially written files can still be recovered.
- The patcher does not modify or distribute the game executable or any proprietary game content.

SHA-256 is an integrity check, not a publisher signature. It detects an altered or corrupted payload but does not prove who made the patch. Use packs from sources you trust. A patch may still be incompatible with a particular game data revision; the manager can restore the files it changed, but it cannot make an incompatible mod compatible.
