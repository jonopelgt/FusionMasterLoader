# FusionMasterLoader

Master Loader for Autodesk Fusion 360.

**Version:** 1.5.2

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
- Update buttons now show a “Starting update…” message and catch errors so you always get feedback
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
6. You will see a “Starting update…” message, then a result message. The add-in is stopped, files are replaced, and it is restarted automatically.

## Notes
- GitHub paths are stored in `~/.fusion_masterloader_repos.json`.
- If an Update button appears to do nothing, the new version will show an immediate message so you know it was clicked.
- Close and reopen the Master Loader dialog after updates to refresh the button list.
