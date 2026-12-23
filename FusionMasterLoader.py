# FusionMasterLoader.py
# Master Loader for Fusion 360 add-ins
# Install / reload / stop add-ins from GitHub (inspired by Git To Fusion)
# Includes a proper command dialog with UI controls

import adsk.core
import adsk.fusion
import traceback
import os
import json
import urllib.request
import zipfile
import shutil
import tempfile

VERSION = "1.0.0"
ADDINS_DIR = os.path.join(os.getenv('APPDATA') if os.name == 'nt' else os.path.expanduser('~/Library/Application Support'),
                          'Autodesk', 'Autodesk Fusion 360', 'API', 'AddIns')

app = None
ui = None
handlers = []

def run(context):
    global app, ui
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface

        # Create command definition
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
            cmd.isOKButtonVisible = False  # we use custom buttons

            # Inputs
            inputs = cmd.commandInputs

            inputs.addTextBoxCommandInput('info', '', 
                f'Master Loader  v{VERSION}\nInstall add-ins from a GitHub repo URL (must contain .py + .manifest in the root).',
                3, True)

            inputs.addStringValueInput('repoUrl', 'GitHub Repo URL', 'https://github.com/jonopelgt/FusionTimeTracker')

            inputs.addBoolValueInput('installBtn', 'Install / Update', False, '', False)
            inputs.addBoolValueInput('refreshBtn', 'Refresh List', False, '', False)

            # List of local add-ins
            inputs.addTextBoxCommandInput('listHeader', '', 'Installed Add-ins:', 1, True)
            list_box = inputs.addTextBoxCommandInput('addinList', '', get_addin_list_text(), 8, True)

            inputs.addStringValueInput('selectedName', 'Selected Add-in Name', '')
            inputs.addBoolValueInput('reloadBtn', 'Reload Selected', False, '', False)
            inputs.addBoolValueInput('stopBtn', 'Stop Selected', False, '', False)

            # Handlers
            on_input = MasterLoaderInputHandler()
            cmd.inputChanged.add(on_input)
            handlers.append(on_input)

            on_execute = MasterLoaderExecuteHandler()
            cmd.execute.add(on_execute)
            handlers.append(on_execute)

        except:
            if ui:
                ui.messageBox('Command created failed:\n{}'.format(traceback.format_exc()))

class MasterLoaderInputHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            changed = args.input
            inputs = args.inputs
            cmd = args.firingEvent.sender

            if changed.id == 'installBtn' and changed.value:
                url = inputs.itemById('repoUrl').value.strip()
                if url:
                    result = install_from_github(url)
                    ui.messageBox(result)
                    # refresh list
                    inputs.itemById('addinList').text = get_addin_list_text()
                changed.value = False

            elif changed.id == 'refreshBtn' and changed.value:
                inputs.itemById('addinList').text = get_addin_list_text()
                changed.value = False

            elif changed.id == 'reloadBtn' and changed.value:
                name = inputs.itemById('selectedName').value.strip()
                if name:
                    result = reload_addin(name)
                    ui.messageBox(result)
                changed.value = False

            elif changed.id == 'stopBtn' and changed.value:
                name = inputs.itemById('selectedName').value.strip()
                if name:
                    result = stop_addin(name)
                    ui.messageBox(result)
                changed.value = False

        except:
            if ui:
                ui.messageBox(traceback.format_exc())

class MasterLoaderExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        # Dialog closed
        pass

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_addin_list_text():
    if not os.path.isdir(ADDINS_DIR):
        return "(AddIns folder not found)"
    lines = []
    for name in sorted(os.listdir(ADDINS_DIR)):
        path = os.path.join(ADDINS_DIR, name)
        if os.path.isdir(path):
            manifest = os.path.join(path, name + '.manifest')
            ver = ''
            if os.path.exists(manifest):
                try:
                    with open(manifest, 'r') as f:
                        data = json.load(f)
                        ver = data.get('version', '')
                except:
                    pass
            lines.append(f"{name}  {ver}")
    return '\n'.join(lines) if lines else "(no add-ins found)"

def install_from_github(repo_url):
    """Download a GitHub repo zip and install it as an add-in."""
    try:
        # Normalize URL
        repo_url = repo_url.rstrip('/')
        if not repo_url.startswith('https://github.com/'):
            return "URL must start with https://github.com/"

        # Convert to zipball URL
        zip_url = repo_url + '/archive/refs/heads/main.zip'
        # Try main, then master
        tmp = tempfile.mkdtemp()
        zip_path = os.path.join(tmp, 'repo.zip')

        try:
            urllib.request.urlretrieve(zip_url, zip_path)
        except:
            zip_url = repo_url + '/archive/refs/heads/master.zip'
            urllib.request.urlretrieve(zip_url, zip_path)

        with zipfile.ZipFile(zip_path, 'r') as z:
            z.extractall(tmp)

        # Find the extracted folder
        extracted = None
        for item in os.listdir(tmp):
            p = os.path.join(tmp, item)
            if os.path.isdir(p) and item != 'repo.zip':
                extracted = p
                break
        if not extracted:
            return "Could not find extracted folder"

        # Find manifest to determine add-in name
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

        # Copy files
        if os.path.exists(target):
            shutil.rmtree(target)
        shutil.copytree(os.path.dirname(manifest_file), target)

        return f"Installed / updated: {addin_name}\nRestart or use Reload if it is already running."

    except Exception as e:
        return f"Install failed:\n{str(e)}"

def reload_addin(name):
    """Stop then start an add-in by name (if Fusion API allows)."""
    try:
        # Fusion does not expose a direct public API to stop/start other add-ins easily.
        # Best we can do is tell the user to use the Scripts and Add-Ins dialog,
        # or try to run the script path.
        addin_path = os.path.join(ADDINS_DIR, name, name + '.py')
        if not os.path.exists(addin_path):
            return f"Add-in '{name}' not found at {addin_path}"

        # Attempt to run it via the scripts manager if possible
        # (limited; user may still need to Stop/Run manually)
        return (f"Reload requested for '{name}'.\n"
                f"In Scripts and Add-Ins:\n"
                f"1. Select {name}\n"
                f"2. Click Stop\n"
                f"3. Click Run")
    except Exception as e:
        return str(e)

def stop_addin(name):
    return (f"Stop requested for '{name}'.\n"
            f"In Scripts and Add-Ins select it and click Stop.")
