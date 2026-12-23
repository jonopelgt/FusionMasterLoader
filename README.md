# FusionMasterLoader

Master Loader for Autodesk Fusion 360.

**Version:** 1.3.0

## Features
- **CD + plug icon** on the UTILITIES menu
- **+ Add Plugin** button — enter a GitHub path and install a new add-in
- Control list for every installed add-in:
  - Up-to-date add-ins show **OK**
  - Out-of-date add-ins show an individual **Update** button
- **Update All Out-of-Date** button
- Each update: stops the add-in (best effort), replaces the files from GitHub, and gives restart steps

## Installation
Use **Git To Fusion** and paste:

```
https://github.com/jonopelgt/FusionMasterLoader
```

Then run **FusionMasterLoader** from Scripts and Add-Ins.

## Usage
1. Click the **Master Loader** icon on the UTILITIES tab.
2. To add a new plugin: paste a GitHub path (e.g. `https://github.com/user/repo`) and click **+ Add Plugin**.
3. Review the list:
   - OK = current
   - Update button = newer version on GitHub
4. Click an individual **Update** button or **Update All Out-of-Date**.
5. Follow the message to Stop then Run the updated add-in in Scripts and Add-Ins.

## Notes
- Known add-ins (FusionTimeTracker, FusionMasterLoader) have automatic GitHub version checks.
- Fusion API cannot fully automatically stop/restart other add-ins; the Update flow replaces files and prompts the Stop/Run steps.
- Close and reopen the Master Loader dialog after adding or updating to refresh the list.
