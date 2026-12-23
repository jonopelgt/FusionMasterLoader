# FusionMasterLoader.py
# Master Loader v1.4.0
# + Add Plugin, Edit GitHub path per plugin, Refresh checks latest from stored path
# Per-add-in OK / Update, Update All, CD+plug icon

import adsk.core
import adsk.fusion
import traceback
import os
import json
import urllib.request
import zipfile
import shutil
import tempfile

VERSION = "1.5.5"
ADDINS_DIR = os.path.join(
    os.getenv('APPDATA') if os.name == 'nt' else os.path.expanduser('~/Library/Application Support'),
    'Autodesk', 'Autodesk Fusion 360', 'API', 'AddIns'
)
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".fusion_masterloader_repos.json")

# Default known mappings (can be overridden by the config file)
DEFAULT_REPOS = {
    'FusionTimeTracker': 'https://github.com/jonopelgt/FusionTimeTracker',
    'FusionMasterLoader': 'https://github.com/jonopelgt/FusionMasterLoader',
}

app = None
ui = None
handlers = []
_icon_path = None

def run(context):
    global app, ui, _icon_path, handlers
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        handlers = []  # clear any previous handlers

        script_dir = os.path.dirname(os.path.abspath(__file__))
        _icon_path = os.path.join(script_dir, 'resources')

        # Always start clean — delete any leftover command definition
        old_cmd = ui.commandDefinitions.itemById('MasterLoaderCmd')
        if old_cmd:
            old_cmd.deleteMe()

        cmd_def = ui.commandDefinitions.addButtonDefinition(
            'MasterLoaderCmd',
            'Master Loader',
            'Install and manage Fusion add-ins from GitHub',
            _icon_path
        )

        on_created = MasterLoaderCreatedHandler()
        cmd_def.commandCreated.add(on_created)
        handlers.append(on_created)

        # Place on UTILITIES tab — remove old control first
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
                        # Remove any existing control so we get a fresh binding
                        existing = panel.controls.itemById('MasterLoaderCmd')
                        if existing:
                            existing.deleteMe()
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
    global handlers
    try:
        # Remove toolbar control first
        design_ws = ui.workspaces.itemById('FusionSolidEnvironment')
        if design_ws:
            for i in range(design_ws.toolbarTabs.count):
                tab = design_ws.toolbarTabs.item(i)
                if tab and 'UTILITIES' in (tab.name or '').upper():
                    for j in range(tab.toolbarPanels.count):
                        p = tab.toolbarPanels.item(j)
                        if p:
                            ctrl = p.controls.itemById('MasterLoaderCmd')
                            if ctrl:
                                ctrl.deleteMe()
                    break
        # Then remove the command definition
        cmd_def = ui.commandDefinitions.itemById('MasterLoaderCmd')
        if cmd_def:
            cmd_def.deleteMe()
    except:
        pass
    handlers = []

# ---------------------------------------------------------------------------
# Config (persisted GitHub paths)
# ---------------------------------------------------------------------------
def load_repos():
    repos = dict(DEFAULT_REPOS)
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                stored = json.load(f)
                repos.update(stored)
        except:
            pass
    return repos

def save_repo(addin_name, repo_url):
    repos = load_repos()
    repos[addin_name] = repo_url.strip()
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(repos, f, indent=2)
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
                'Up-to-date = OK. Out-of-date = Update button.\n'
                '+ Add Plugin or Edit to set/change a GitHub path.\n'
                'Refresh checks the latest version from the stored GitHub path.',
                5, True)

            inputs.addStringValueInput('newRepoUrl', 'GitHub path to add', 'https://github.com/user/repo')
            inputs.addBoolValueInput('addBtn', '+ Add Plugin', False, '', False)

            inputs.addBoolValueInput('updateAllBtn', 'Update All Out-of-Date', False, '', False)
            inputs.addBoolValueInput('refreshBtn', 'Refresh List', False, '', False)

            inputs.addTextBoxCommandInput('sep', '', '— Installed Add-ins —', 1, True)

            build_addin_controls(inputs)

            # Status area at the bottom
            inputs.addTextBoxCommandInput('statusBox', 'Status', 'Ready.', 4, True)

            on_input = MasterLoaderInputHandler()
            cmd.inputChanged.add(on_input)
            handlers.append(on_input)

        except:
            if ui:
                ui.messageBox('Command created failed:\n{}'.format(traceback.format_exc()))

def build_addin_controls(inputs):
    if not os.path.isdir(ADDINS_DIR):
        inputs.addTextBoxCommandInput('none', '', '(AddIns folder not found)', 1, True)
        return

    repos = load_repos()
    for name in sorted(os.listdir(ADDINS_DIR)):
        path = os.path.join(ADDINS_DIR, name)
        if not os.path.isdir(path):
            continue
        local_ver = get_local_version(name)
        gh_ver = get_github_version(name)
        is_outdated = (gh_ver != '?' and local_ver != gh_ver)
        repo = repos.get(name, '')

        status = f"{name}   Local: {local_ver}   GitHub: {gh_ver}"
        if repo:
            status += f"\n  Path: {repo}"
        if is_outdated:
            status += "   — OUT OF DATE"
            inputs.addTextBoxCommandInput(f'status_{name}', '', status, 2, True)
            inputs.addBoolValueInput(f'update_{name}', f'Update {name}', False, '', False)
        else:
            status += "   — OK"
            inputs.addTextBoxCommandInput(f'status_{name}', '', status, 2, True)

        # Edit button for every plugin
        inputs.addBoolValueInput(f'edit_{name}', f'Edit path for {name}', False, '', False)

class MasterLoaderInputHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            changed = args.input
            inputs = args.inputs

            if changed.id == 'addBtn' and changed.value:
                url = inputs.itemById('newRepoUrl').value.strip()
                status = inputs.itemById('statusBox')
                if url:
                    status.text = f"Adding from {url}..."
                    result = install_from_github(url)
                    name = extract_addin_name_from_url(url)
                    if name:
                        save_repo(name, url)
                    status.text = result + "\n\nClose and reopen to see the new plugin."
                else:
                    status.text = "Enter a GitHub path (e.g. https://github.com/user/repo)"
                changed.value = False

            elif changed.id == 'refreshBtn' and changed.value:
                status = inputs.itemById('statusBox')
                lines = ["Version check (from stored GitHub paths):"]
                if os.path.isdir(ADDINS_DIR):
                    for name in sorted(os.listdir(ADDINS_DIR)):
                        if os.path.isdir(os.path.join(ADDINS_DIR, name)):
                            local = get_local_version(name)
                            gh = get_github_version(name)
                            st = "OUT OF DATE" if (gh != '?' and local != gh) else "OK"
                            lines.append(f"{name}: Local {local} | GitHub {gh} → {st}")
                status.text = '\n'.join(lines) + "\n\nClose and reopen to refresh the buttons."
                changed.value = False

            elif changed.id == 'updateAllBtn' and changed.value:
                status = inputs.itemById('statusBox')
                status.text = "Starting Update All..."
                results = []
                repos = load_repos()
                for name in repos.keys():
                    if is_outdated(name):
                        try:
                            results.append(update_and_restart(name))
                        except Exception as e:
                            results.append(f"{name} failed: {str(e)}")
                status.text = '\n\n'.join(results) if results else "All known add-ins are up to date."
                changed.value = False

            elif changed.id.startswith('update_') and changed.value:
                name = changed.id[len('update_'):]
                status = inputs.itemById('statusBox')
                status.text = f"Starting update for {name}..."
                try:
                    result = update_and_restart(name)
                    status.text = result
                except Exception as e:
                    status.text = f"Update failed for {name}:\n{traceback.format_exc()}"
                changed.value = False

            elif changed.id.startswith('edit_') and changed.value:
                name = changed.id[len('edit_'):]
                repos = load_repos()
                current = repos.get(name, '')
                inputs.itemById('newRepoUrl').value = current or 'https://github.com/user/repo'
                inputs.itemById('statusBox').text = f"Edit GitHub path for {name}.\nPath is now in the top field.\nClick + Add Plugin to save it."
                changed.value = False

        except:
            if ui:
                ui.messageBox(traceback.format_exc())

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def extract_addin_name_from_url(repo_url):
    """Best-effort name from the last part of the GitHub URL."""
    try:
        return repo_url.rstrip('/').split('/')[-1]
    except:
        return None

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
    """Fetch version via the GitHub API (more up-to-date than raw CDN)."""
    repos = load_repos()
    repo = repos.get(addin_name)
    if not repo:
        return "?"
    try:
        # Convert https://github.com/owner/repo → API contents URL
        parts = repo.rstrip('/').replace('https://github.com/', '').split('/')
        if len(parts) < 2:
            return "?"
        owner, repo_name = parts[0], parts[1]
        api_url = f"https://api.github.com/repos/{owner}/{repo_name}/contents/{addin_name}.manifest"
        # Cache-bust
        import time
        api_url += f"?t={int(time.time())}"
        req = urllib.request.Request(
            api_url,
            headers={
                'User-Agent': 'FusionMasterLoader',
                'Accept': 'application/vnd.github.raw',
                'Cache-Control': 'no-cache'
            }
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            ver = data.get('version')
            if ver:
                return str(ver)
    except:
        pass
    # Fallback to raw CDN with cache-bust
    try:
        raw_base = repo.rstrip('/').replace('https://github.com/', 'https://raw.githubusercontent.com/')
        for branch in ('main', 'master'):
            raw_url = f"{raw_base}/{branch}/{addin_name}.manifest?t={int(time.time())}"
            req = urllib.request.Request(raw_url, headers={'User-Agent': 'FusionMasterLoader', 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode())
                ver = data.get('version')
                if ver:
                    return str(ver)
    except:
        pass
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

        # Remember the path
        save_repo(addin_name, repo_url)

        return f"Files updated: {addin_name}"

    except Exception as e:
        return f"Install failed: {str(e)}"

def restart_addin(addin_name):
    """Stop the add-in if running, then start it again using app.scripts."""
    try:
        scripts = app.scripts
        if not scripts:
            return "Could not access scripts collection"
        target = None
        for s in scripts:
            if s and s.isValid and s.name == addin_name:
                target = s
                break
        if not target:
            return f"Add-in '{addin_name}' not found in scripts list"
        was_running = False
        try:
            if target.isRunning:
                target.stop()
                was_running = True
        except:
            pass
        # Small delay so Fusion finishes unloading
        import time
        time.sleep(0.5)
        success = target.run(False)  # False = don't wait (add-ins run continuously)
        if success:
            return f"Restarted {addin_name}" + (" (was running)" if was_running else "")
        else:
            return f"Updated files for {addin_name} but restart returned false"
    except Exception as e:
        return f"Restart failed for {addin_name}: {str(e)}"

def update_and_restart(addin_name):
    """Update files from GitHub then automatically restart the add-in."""
    try:
        repos = load_repos()
        repo_url = repos.get(addin_name)
        if not repo_url:
            return f"No GitHub path configured for {addin_name}. Use Edit to set one."

        msg = f"{addin_name}:\n"
        # Update the files first
        result = install_from_github(repo_url)
        msg += result + "\n"
        # Then restart
        restart_msg = restart_addin(addin_name)
        msg += restart_msg
        return msg

    except Exception as e:
        return f"{addin_name} update failed: {str(e)}"
