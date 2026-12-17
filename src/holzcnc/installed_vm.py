"""Provision and open the private VirtualBox appliance shipped with Windows setup."""

import ctypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback
import winreg

from .work_offsets import settings_directory

VM_NAME = "HolzCNC XpertMILL XP32"
VM_MARKER = "xpertmill-vm.txt"
VM_LOG = "VM-Einrichtung.log"
SHARES = (
    ("HOLZCNC", "XpertMILL-Import", ("--readonly",)),
    ("HOLZCNC_OUT", "XpertMILL-Rueckgabe", ()),
)


def vbox_manage():
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Oracle\VirtualBox",
                            access=winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            directory = Path(winreg.QueryValueEx(key, "InstallDir")[0])
    except OSError:
        directory = Path(os.environ["ProgramFiles"]) / "Oracle" / "VirtualBox"
    executable = directory / "VBoxManage.exe"
    if not executable.is_file():
        raise FileNotFoundError("VirtualBox fehlt. Das HolzCNC-Komplettsetup erneut ausführen.")
    return executable


def vbox(*arguments):
    executable = vbox_manage()
    # Give VirtualBox its own Qt plugins and DLLs.
    bundle = getattr(sys, "_MEIPASS", None)
    environment = os.environ.copy()
    if bundle:
        for name in ("PATH", "QT_PLUGIN_PATH", "QML2_IMPORT_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH"):
            entries = environment.get(name, "").split(os.pathsep)
            environment[name] = os.pathsep.join(
                entry for entry in entries if entry and not Path(entry).is_relative_to(bundle)
            )
    ctypes.windll.kernel32.SetDllDirectoryW(None)
    try:
        result = subprocess.run(
            [str(executable), *map(str, arguments)],
            cwd=executable.parent, env=environment, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    finally:
        ctypes.windll.kernel32.SetDllDirectoryW(bundle)
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"VirtualBox ({arguments[0]}, Fehler {result.returncode})\n{detail}")
    return result.stdout


def machine_id():
    registered = vbox("list", "vms")
    match = re.search(rf'^"{re.escape(VM_NAME)}" (\{{[0-9a-fA-F-]+\}})$',
                      registered, flags=re.MULTILINE)
    return match[1] if match else None


def machine_info(vm_id):
    return dict(line.split("=", 1) for line in
                vbox("showvminfo", vm_id, "--machinereadable").splitlines() if "=" in line)


def configure_vm(appliance, data):
    vm_home = data / "VMs"
    vm_home.mkdir(parents=True, exist_ok=True)
    configuration = vm_home / VM_NAME / f"{VM_NAME}.vbox"
    vm_id = machine_id()
    if vm_id is None:
        if configuration.is_file():
            vbox("registervm", configuration)
        else:
            vbox("import", appliance, "--vsys", "0", "--vmname", VM_NAME,
                 "--basefolder", vm_home, "--settingsfile", configuration,
                 "--options", "importtovdi,keepallmacs")
        vm_id = machine_id()
        if vm_id is None:
            raise RuntimeError("Die XP-VM wurde nicht in VirtualBox registriert.")

    info = machine_info(vm_id)
    cfg_file = info.get("CfgFile", "").strip('"').replace("\\\\", "\\")
    if not cfg_file or Path(cfg_file).resolve() != configuration.resolve():
        raise RuntimeError(f"In VirtualBox ist bereits eine andere VM namens {VM_NAME} registriert.")

    for _, folder, _ in SHARES:
        (data / folder).mkdir(exist_ok=True)
    for name in ("XP-Verknuepfungen.vbs", "PRUEFUNG.NC"):
        source = Path(sys._MEIPASS) / "xpertmill-setup" / name
        target = data / "XpertMILL-Import" / name
        if not target.exists():
            shutil.copyfile(source, target)

    marker = data / VM_MARKER
    if marker.is_file() and marker.read_text(encoding="ascii").strip() == vm_id:
        return

    if info.get("VMState") != '"poweroff"':
        raise RuntimeError("XP vollständig herunterfahren und das HolzCNC-Setup erneut ausführen.")
    vbox("modifyvm", vm_id, "--nic1=none", "--clipboard-mode=disabled",
         "--drag-and-drop=disabled", "--usb-ohci=on", "--usb-ehci=on", "--usb-xhci=off")
    existing_shares = {value.strip('"') for key, value in info.items()
                       if key.startswith("SharedFolderNameMachineMapping")}
    for name, folder, options in SHARES:
        if name in existing_shares:
            vbox("sharedfolder", "remove", vm_id, "--name", name)
        vbox("sharedfolder", "add", vm_id, "--name", name,
             "--hostpath", data / folder, *options)

    pending = marker.with_suffix(".tmp")
    pending.write_text(vm_id + "\n", encoding="ascii")
    pending.replace(marker)


def configure_from_setup(appliance):
    data = settings_directory()
    data.mkdir(parents=True, exist_ok=True)
    log = data / VM_LOG
    try:
        configure_vm(appliance, data)
    except (OSError, RuntimeError) as error:
        log.write_text(f"{error}\n\n{traceback.format_exc()}", encoding="utf-8")
        return 1
    log.write_text("XP-VM und Freigaben sind eingerichtet.\n", encoding="utf-8")
    return 0


def open_xpertmill(parent=None):
    from PySide6.QtWidgets import QMessageBox

    try:
        marker = settings_directory() / VM_MARKER
        if not marker.is_file():
            raise FileNotFoundError("Die XP-VM fehlt. Das HolzCNC-Komplettsetup erneut ausführen.")
        vm_id = marker.read_text(encoding="ascii").strip()
        if machine_id() != vm_id:
            raise RuntimeError("Die XP-VM ist nicht registriert. Das HolzCNC-Komplettsetup erneut ausführen.")
        if machine_info(vm_id).get("VMState") != '"running"':
            vbox("startvm", vm_id, "--type", "gui")
    except (OSError, RuntimeError) as error:
        QMessageBox.warning(parent, "XpertMILL öffnen", str(error))
