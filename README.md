# FusionMasterLoader

Master Loader for Autodesk Fusion 360.

**Version:** 1.1.0

Install and manage other add-ins from GitHub with a UI.

## Features
- Button on the **UTILITIES** tab
- Dialog with:
  - GitHub repo URL input + **Install / Update from URL**
  - List of installed add-ins showing **Local version | GitHub version** (marks differences with *)
  - **Update Selected (Stop → Load → Restart)** button
  - **Refresh List** button
- Downloads the repo zip, finds the `.manifest`, and installs/updates the add-in

## Installation
Use **Git To Fusion** and paste:

```
https://github.com/jonopelgt/FusionMasterLoader
```

Then run **FusionMasterLoader** from Scripts and Add-Ins.

## Usage
1. Click the **Master Loader** button on the UTILITIES tab.
2. The list shows each add-in with its local version and the latest GitHub version.
3. To update one:
   - Type its name in **Add-in to Update**
   - Click **Update Selected (Stop → Load → Restart)**
   - Follow the on-screen note to Stop then Run it in Scripts and Add-Ins (Fusion API limits full automatic restart of other add-ins).
4. Or paste any GitHub URL and use **Install / Update from URL**.

## Notes
- Known add-ins (FusionTimeTracker, FusionMasterLoader) have their GitHub versions checked automatically.
- Other add-ins show "?" for GitHub version unless a mapping is added.
- Full automatic stop/restart of other add-ins is limited by the Fusion API; the Update button replaces the files and gives clear Stop/Run steps.
