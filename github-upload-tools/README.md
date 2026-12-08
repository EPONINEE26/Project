# Complete GitHub upload

The original repository and its staged files are preserved. The upload snapshot
is in `../github-upload-ready/repository`, at commit
`25caf27fb623bce2d953cc62dde84f641931107a`.

This snapshot contains all 17,588 originally indexed files. Files above 10 MiB
use Git LFS. The single database above 2 GiB is stored as three LFS parts, with
its original path, size and SHA-256 in `large-files-manifest.json`.

The snapshot directory is for uploading; it is not a full working checkout.
Continue using the original project files. Do not delete or edit the source
files or this snapshot while the upload is running. LFS storage uses hard links
to avoid duplicating 12.47 GiB on a drive with limited free space.

To retry an interrupted upload from PowerShell:

```powershell
git -c safe.directory=C:/workspace/Project/github-upload-ready/repository -C C:/workspace/Project/github-upload-ready/repository push --progress -u origin master
```

Already uploaded LFS objects are reused on retry. This command does not change
the original repository's history. Its old commits still contain oversized
blobs, so pushing from the original repository would repeat the original error.

After cloning the uploaded repository:

```powershell
git lfs pull
python restore-large-files.py
```

Restoration verifies every part and the completed file before placing it at its
original path. Existing destination files are never overwritten.

Coverage and size checks are recorded in `../github-upload-ready/report.json`.
