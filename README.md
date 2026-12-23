# FusionMasterLoader

Master Loader for Autodesk Fusion 360.

**Version:** 1.4.0

## Features
- **CD + plug icon** on the UTILITIES menu
- **+ Add Plugin** — enter a GitHub path and install a new add-in
- **Edit path** button on every plugin — update the stored GitHub path
- Control list for every installed add-in:
  - Up-to-date add-ins show **OK**
  - Out-of-date add-ins show an individual **Update** button
- **Update All Out-of-Date** button
- **Refresh List** checks the latest version from each stored GitHub path
- GitHub paths are saved locally so they persist across sessions

## Installation
Use **Git To Fusion** and paste:

```
https://github.com/jonopelgt/FusionMasterLoader
```

Then run **FusionMasterLoader** from Scripts and Add-Ins.

## Usage
1. Click the **Master Loader** icon on the UTILITIES tab.
2. To add a new plugin: paste a GitHub path and click **+ Add Plugin**.
3. To change a plugin's GitHub path: click its **Edit path** button, update the path in the top field, then click **+ Add Plugin** (or use Update).
4. Click **Refresh List**, then close and reopen the dialog — versions are re-checked from the stored GitHub paths.
5. Click an individual **Update** button or **Update All Out-of-Date**.
6. Follow the message to Stop then Run the updated add-in in Scripts and Add-Ins.

## Notes
- GitHub paths are stored in `~/.fusion_masterloader_repos.json`.
- Default mappings exist for FusionTimeTracker and FusionMasterLoader.
- Close and reopen the Master Loader dialog after adding, editing, or refreshing to see updated status.
