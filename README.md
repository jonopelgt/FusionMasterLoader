# FusionMasterLoader

Master Loader for Autodesk Fusion 360.

Install and manage other add-ins from GitHub with a simple UI (inspired by Git To Fusion).

## Features
- Button on the **UTILITIES** tab (ADD-INS panel)
- Dialog with:
  - GitHub repo URL input
  - **Install / Update** button
  - List of currently installed add-ins
  - **Refresh List**, **Reload Selected**, **Stop Selected** buttons
- Downloads the repo zip, finds the `.manifest`, and installs the add-in into the Fusion AddIns folder

## Installation
Use **Git To Fusion** and paste:

```
https://github.com/jonopelgt/FusionMasterLoader
```

Or download the files and place the folder in your AddIns directory.

Then run **FusionMasterLoader** from Scripts and Add-Ins.

## Usage
1. Click the **Master Loader** button on the UTILITIES tab.
2. Paste a GitHub repo URL (the repo must have a `.py` and `.manifest` in the root or a subfolder).
3. Click **Install / Update**.
4. Use the list and buttons to refresh or manage existing add-ins.

## Notes
- Reload / Stop currently guide you to the Scripts and Add-Ins dialog (Fusion API has limited public control over other add-ins).
- Version 1.0.0
