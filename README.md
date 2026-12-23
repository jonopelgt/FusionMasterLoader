# FusionMasterLoader

Master Loader for Autodesk Fusion 360.

**Version:** 1.5.4

## Features
- **CD + plug icon** on the UTILITIES menu
- **+ Add Plugin** — enter a GitHub path and install a new add-in
- **Edit path** button on every plugin — update the stored GitHub path
- Control list for every installed add-in:
  - Up-to-date add-ins show **OK**
  - Out-of-date add-ins show an individual **Update** button
- **Update All Out-of-Date** button
- **Auto restart**: after updating files, the add-in is automatically stopped and restarted
- **Refresh List** shows the actual Local vs GitHub version (cache-busted)
- **Status area at the bottom of the dialog** — Update, Refresh, Add, and Edit results appear there instead of multiple message boxes
- **Clean restart**: the toolbar button and command definition are fully removed and recreated on every start
- GitHub paths are saved locally so they persist across sessions

## Installation
Use **Git To Fusion** and paste:

```
https://github.com/jonopelgt/FusionMasterLoader
```

Then run **FusionMasterLoader** from Scripts and Add-Ins.

## Usage
1. Click the **Master Loader** icon on the UTILITIES tab.
2. To add a new plugin: paste a GitHub path and click **+ Add Plugin**. Status appears at the bottom.
3. To change a plugin's GitHub path: click its **Edit path** button, update the path in the top field, then click **+ Add Plugin**.
4. Click **Refresh List** — the version comparison appears in the status area at the bottom.
5. Click an individual **Update** button or **Update All Out-of-Date**. Progress and results appear in the status area (no extra dialogs).
6. The add-in is stopped, files are replaced, and it is restarted automatically.

## Notes
- GitHub paths are stored in `~/.fusion_masterloader_repos.json`.
- All status messages now appear in the text area at the bottom of the dialog.
- Close and reopen the Master Loader dialog after updates to refresh the button list.
