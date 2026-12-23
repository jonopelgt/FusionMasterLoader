# FusionMasterLoader.py
# Master Loader v1.2.0
# Per-add-in status (OK or Update button) + Update All
# Stop → update files → restart for each add-in
# CD + plug icon on UTILITIES menu

import adsk.core
import adsk.fusion
import traceback
import os
import json
import urllib.request
import zipfile
import shutil
import tempfile

VERSION = "1.3.0"
ADDINS_DIR = os.path.join(
    os.getenv('APPDATA') if os.name == 'nt' else os.path.expanduser('~/Library/Application Support'),
    'Autodesk', 'Autodesk Fusion 360', 'API', 'AddIns'
)

# Known GitHub mappings (extend as needed)
KNOWN_REPOS = {
    'FusionTimeTracker': 'https://github.com/jonopelgt/FusionTimeTracker',
    'FusionMasterLoader': 'https://github.com/jonopelgt/FusionMasterLoader',
}

app = None
ui = None
handlers = []
_icon_path = None

def run(context):
    global app, ui, _icon_path
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface

        # Icon folder (resources next to this script)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        _icon_path = os.path.join(script_dir, 'resources')

        cmd_def = ui.commandDefinitions.itemById('MasterLoaderCmd')
        if not cmd_def:
            cmd_def = ui.commandDefinitions.addButtonDefinition(
                'MasterLoaderCmd',
                'Master Loader',
                'Install and manage Fusion add-ins from GitHub',
                _icon_path
            )

        on_created = MasterLoaderCreatedHandler()
        cmd_def.commandCreated.add(on_created)
        handlers.append(on_created)

        # Place on UTILITIES tab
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
                'Up-to-date add-ins show OK. Out-of-date ones have an Update button.\n'
                'Use + to add a new plugin from a GitHub path.',
                4, True)

            inputs.addStringValueInput('newRepoUrl', 'GitHub path to add', 'https://github.com/user/repo')
            inputs.addBoolValueInput('addBtn', '+ Add Plugin', False, '', False)

            inputs.addBoolValueInput('updateAllBtn', 'Update All Out-of-Date', False, '', False)
            inputs.addBoolValueInput('refreshBtn', 'Refresh List', False, '', False)

            inputs.addTextBoxCommandInput('sep', '', '— Installed Add-ins —', 1, True)

            # Dynamic per-add-in controls
            build_addin_controls(inputs)

            on_input = MasterLoaderInputHandler()
            cmd.inputChanged.add(on_input)
            handlers.append(on_input)

        except:
            if ui:
                ui.messageBox('Command created failed:\n{}'.format(traceback.format_exc()))

def build_addin_controls(inputs):
    """Create a status line (and Update button if needed) for each add-in."""
    if not os.path.isdir(ADDINS_DIR):
        inputs.addTextBoxCommandInput('none', '', '(AddIns folder not found)', 1, True)
        return

    for name in sorted(os.listdir(ADDINS_DIR)):
        path = os.path.join(ADDINS_DIR, name)
        if not os.path.isdir(path):
            continue
        local_ver = get_local_version(name)
        gh_ver = get_github_version(name)
        is_outdated = (gh_ver != '?' and local_ver != gh_ver)

        status = f"{name}   Local: {local_ver}   GitHub: {gh_ver}"
        if is_outdated:
            status += "   — OUT OF DATE"
            inputs.addTextBoxCommandInput(f'status_{name}', '', status, 1, True)
            inputs.addBoolValueInput(f'update_{name}', f'Update {name}', False, '', False)
        else:
            status += "   — OK"
            inputs.addTextBoxCommandInput(f'status_{name}', '', status, 1, True)

class MasterLoaderInputHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            changed = args.input
            inputs = args.inputs

            if changed.id == 'addBtn' and changed.value:
                url = inputs.itemById('newRepoUrl').value.strip()
                if url:
                    result = install_from_github(url)
                    ui.messageBox(result + "\n\nClose and reopen Master Loader to see the new plugin.")
                else:
                    ui.messageBox("Enter a GitHub path (e.g. https://github.com/user/repo)")
                changed.value = False

            elif changed.id == 'refreshBtn' and changed.value:
                # Simplest refresh: tell user to close and reopen the dialog
                ui.messageBox("Close this dialog and open Master Loader again to refresh the list.")
                changed.value = False

            elif changed.id == 'updateAllBtn' and changed.value:
                results = []
                for name in list(KNOWN_REPOS.keys()):
                    if is_outdated(name):
                        results.append(update_and_restart(name))
                ui.messageBox('\n\n'.join(results) if results else "All known add-ins are up to date.")
                changed.value = False

            elif changed.id.startswith('update_') and changed.value:
                name = changed.id[len('update_'):]
                result = update_and_restart(name)
                ui.messageBox(result)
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
    repo = KNOWN_REPOS.get(addin_name)
    if not repo:
        return "?"
    raw_url = repo.replace('https://github.com/', 'https://raw.githubusercontent.com/') + '/main/' + addin_name + '.manifest'
    try:
        with urllib.request.urlopen(raw_url, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            return data.get('version', '?')
    except:
        return "?"

def is_outdated(addin_name):
    local = get_local_version(addin_name)
    gh = get_github_version(addin_name)
    return gh != '?' and local != gh

def install_from_github(repo_url):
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
            return "No .manifest file found"

        addin_name = os.path.splitext(os.path.basename(manifest_file))[0]
        target = os.path.join(ADDINS_DIR, addin_name)

        if os.path.exists(target):
            shutil.rmtree(target)
        shutil.copytree(os.path.dirname(manifest_file), target)

        return f"Files updated: {addin_name}"

    except Exception as e:
        return f"Install failed: {str(e)}"

def update_and_restart(addin_name):
    """Stop (best effort) → update files → restart (best effort)."""
    try:
        repo_url = KNOWN_REPOS.get(addin_name)
        if not repo_url:
            return f"No GitHub URL configured for {addin_name}"

        # Best-effort stop message (Fusion API cannot fully stop other add-ins programmatically)
        msg = f"{addin_name}:\n"

        # Update files
        result = install_from_github(repo_url)
        msg += result + "\n"

        # Best-effort restart guidance
        msg += (f"To restart: Scripts and Add-Ins → select {addin_name} → Stop → Run\n"
                f"(Fusion API does not allow fully automatic stop/restart of other add-ins.)")

        return msg

    except Exception as e:
        return f"{addin_name} update failed: {str(e)}"
