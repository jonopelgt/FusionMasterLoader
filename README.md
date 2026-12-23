# FusionMasterLoader

Master Loader for Autodesk Fusion 360.

**Version:** 1.5.3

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
- Update buttons show immediate feedback and catch errors
- **Clean restart**: the toolbar button and command definition are fully removed and recreated on every start, so buttons keep working after Stop → Run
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
3. To change a plugin's GitHub path: click its **Edit path** button, update the path in the top field, then click **+ Add Plugin**.
4. Click **Refresh List** to see live Local vs GitHub versions.
5. Click an individual **Update** button or **Update All Out-of-Date**.
6. The add-in is stopped, files are replaced, and it is restarted automatically.

## Notes
- GitHub paths are stored in `~/.fusion_masterloader_repos.json`.
- After a Stop → Run (or an auto-restart), the Master Loader button is recreated cleanly so the dialog and its Update buttons continue to work.
- Close and reopen the Master Loader dialog after updates to refresh the button list.
