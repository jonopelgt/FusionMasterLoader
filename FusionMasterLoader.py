# FusionMasterLoader.py
# Master Loader for Fusion 360 add-ins
# Install / update / manage add-ins from GitHub with UI
# Shows current version vs GitHub version and can stop → update → restart

import adsk.core
import adsk.fusion
import traceback
import os
import json
import urllib.request
import zipfile
import shutil
import tempfile
import re

VERSION = "1.1.0"
ADDINS_DIR = os.path.join(
    os.getenv('APPDATA') if os.name == 'nt' else os.path.expanduser('~/Library/Application Support'),
    'Autodesk', 'Autodesk Fusion 360', 'API', 'AddIns'
)

app = None
ui = None
handlers = []

def run(context):
    global app, ui
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface

        cmd_def = ui.commandDefinitions.itemById('MasterLoaderCmd')
        if not cmd_def:
            cmd_def = ui.commandDefinitions.addButtonDefinition(
                'MasterLoaderCmd',
                'Master Loader',
                'Install and manage Fusion add-ins from GitHub',
                ''
            )

        on_created = MasterLoaderCreatedHandler()
        cmd_def.commandCreated.add(on_created)
        handlers.append(on_created)

        # Place button on UTILITIES tab
        try:
            design_ws = ui.workspaces.itemById('FusionSolidEnvironment')
            if design_ws:
                utilities_tab = None
                for i in range(design_ws.toolbarTabs.count):
                    tab = design_ws.toolbarTabs.item(i)
                    if tab and 'UTILITIES' in (tab.name or '').upper():
                        utilities_tab = tab
                        break
                if utilities_tab:
                    panel = None
                    for i in range(utilities_tab.toolbarPanels.count):
                        p = utilities_tab.toolbarPanels.item(i)
                        if p and 'ADD-INS' in (p.name or '').upper():
                            panel = p
                            break
                    if not panel:
                        panel = utilities_tab.toolbarPanels.add('MasterLoaderPanel', 'Master Loader')
                    if panel:
                        existing = panel.controls.itemById('MasterLoaderCmd')
                        if not existing:
                            ctrl = panel.controls.addCommand(cmd_def)
                            if ctrl:
                                try:
                                    ctrl.isPromoted = True
                                    ctrl.isPromotedByDefault = True
                                except:
                                    pass
        except:
            pass

    except:
        if ui:
            ui.messageBox('Master Loader failed to start:\n{}'.format(traceback.format_exc()))

def stop(context):
    try:
        cmd_def = ui.commandDefinitions.itemById('MasterLoaderCmd')
        if cmd_def:
            cmd_def.deleteMe()
    except:
        pass

# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
class MasterLoaderCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            cmd = args.command
            cmd.isOKButtonVisible = False

            inputs = cmd.commandInputs

            inputs.addTextBoxCommandInput('info', '',
                f'Master Loader  v{VERSION}\n'
                'Install or update add-ins from a GitHub repo URL.\n'
                'List shows local version vs latest GitHub version.',
                4, True)

            inputs.addStringValueInput('repoUrl', 'GitHub Repo URL', 'https://github.com/jonopelgt/FusionTimeTracker')
            inputs.addBoolValueInput('installBtn', 'Install / Update from URL', False, '', False)

            inputs.addTextBoxCommandInput('listHeader', '', 'Installed Add-ins (Local | GitHub):', 1, True)
            inputs.addTextBoxCommandInput('addinList', '', get_addin_list_text(), 10, True)

            inputs.addStringValueInput('selectedName', 'Add-in to Update', '')
            inputs.addBoolValueInput('updateBtn', 'Update Selected (Stop → Load → Restart)', False, '', False)
            inputs.addBoolValueInput('refreshBtn', 'Refresh List', False, '', False)

            on_input = MasterLoaderInputHandler()
            cmd.inputChanged.add(on_input)
            handlers.append(on_input)

        except:
            if ui:
                ui.messageBox('Command created failed:\n{}'.format(traceback.format_exc()))

class MasterLoaderInputHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            changed = args.input
            inputs = args.inputs

            if changed.id == 'installBtn' and changed.value:
                url = inputs.itemById('repoUrl').value.strip()
                if url:
                    result = install_from_github(url)
                    ui.messageBox(result)
                    inputs.itemById('addinList').text = get_addin_list_text()
                changed.value = False

            elif changed.id == 'refreshBtn' and changed.value:
                inputs.itemById('addinList').text = get_addin_list_text()
                changed.value = False

            elif changed.id == 'updateBtn' and changed.value:
                name = inputs.itemById('selectedName').value.strip()
                if name:
                    result = update_and_restart(name)
                    ui.messageBox(result)
                    inputs.itemById('addinList').text = get_addin_list_text()
                else:
                    ui.messageBox("Enter the add-in name to update.")
                changed.value = False

        except:
            if ui:
                ui.messageBox(traceback.format_exc())

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_local_version(addin_name):
    manifest = os.path.join(ADDINS_DIR, addin_name, addin_name + '.manifest')
    if not os.path.exists(manifest):
        return "?"
    try:
        with open(manifest, 'r') as f:
            data = json.load(f)
            return data.get('version', '?')
    except:
        return "?"

def get_github_version(addin_name):
    """Try to read version from a known GitHub repo. Falls back to '?'."""
    # Simple mapping for known add-ins; can be extended
    known = {
        'FusionTimeTracker': 'https://raw.githubusercontent.com/jonopelgt/FusionTimeTracker/main/FusionTimeTracker.manifest',
        'FusionMasterLoader': 'https://raw.githubusercontent.com/jonopelgt/FusionMasterLoader/main/FusionMasterLoader.manifest',
    }
    url = known.get(addin_name)
    if not url:
        return "?"
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            return data.get('version', '?')
    except:
        return "?"

def get_addin_list_text():
    if not os.path.isdir(ADDINS_DIR):
        return "(AddIns folder not found)"
    lines = []
    for name in sorted(os.listdir(ADDINS_DIR)):
        path = os.path.join(ADDINS_DIR, name)
        if os.path.isdir(path):
            local_ver = get_local_version(name)
            gh_ver = get_github_version(name)
            marker = " *" if (gh_ver != "?" and local_ver != gh_ver) else ""
            lines.append(f"{name}   Local: {local_ver}   GitHub: {gh_ver}{marker}")
    return '\n'.join(lines) if lines else "(no add-ins found)"

def install_from_github(repo_url):
    """Download a GitHub repo zip and install it as an add-in."""
    try:
        repo_url = repo_url.rstrip('/')
        if not repo_url.startswith('https://github.com/'):
            return "URL must start with https://github.com/"

        zip_url = repo_url + '/archive/refs/heads/main.zip'
        tmp = tempfile.mkdtemp()
        zip_path = os.path.join(tmp, 'repo.zip')

        try:
            urllib.request.urlretrieve(zip_url, zip_path)
        except:
            zip_url = repo_url + '/archive/refs/heads/master.zip'
            urllib.request.urlretrieve(zip_url, zip_path)

        with zipfile.ZipFile(zip_path, 'r') as z:
            z.extractall(tmp)

        extracted = None
        for item in os.listdir(tmp):
            p = os.path.join(tmp, item)
            if os.path.isdir(p):
                extracted = p
                break
        if not extracted:
            return "Could not find extracted folder"

        manifest_file = None
        for root, dirs, files in os.walk(extracted):
            for f in files:
                if f.endswith('.manifest'):
                    manifest_file = os.path.join(root, f)
                    break
        if not manifest_file:
            return "No .manifest file found in the repository"

        addin_name = os.path.splitext(os.path.basename(manifest_file))[0]
        target = os.path.join(ADDINS_DIR, addin_name)

        if os.path.exists(target):
            shutil.rmtree(target)
        shutil.copytree(os.path.dirname(manifest_file), target)

        return f"Installed / updated: {addin_name}"

    except Exception as e:
        return f"Install failed:\n{str(e)}"

def update_and_restart(addin_name):
    """Stop (best effort) → download latest → restart (best effort)."""
    try:
        # Known repo URLs
        known_repos = {
            'FusionTimeTracker': 'https://github.com/jonopelgt/FusionTimeTracker',
            'FusionMasterLoader': 'https://github.com/jonopelgt/FusionMasterLoader',
        }
        repo_url = known_repos.get(addin_name)
        if not repo_url:
            return (f"No GitHub URL configured for '{addin_name}'.\n"
                    "Use the URL field and Install/Update button instead.")

        # Best-effort stop note (Fusion API has limited public control)
        stop_msg = f"Stopping '{addin_name}' (use Scripts and Add-Ins → Stop if it is still running)..."

        # Install new files
        install_result = install_from_github(repo_url)

        # Best-effort restart note
        restart_msg = (f"\n\nFiles updated.\n"
                       f"To restart:\n"
                       f"1. Scripts and Add-Ins → select {addin_name}\n"
                       f"2. Click Stop (if running)\n"
                       f"3. Click Run")

        return stop_msg + "\n" + install_result + restart_msg

    except Exception as e:
        return f"Update failed:\n{str(e)}"
