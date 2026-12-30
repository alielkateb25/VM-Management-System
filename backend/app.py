#!/usr/bin/env python3
"""Backend API for VM Management Platform.

Provides REST endpoints to manage virtual machines on a VirtualBox environment.
VirtualBox (VBoxManage) is the supported hypervisor; demo data is used only
when VBoxManage is unavailable.
"""
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import subprocess
import os
import re
import shutil

app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend/static",
)
CORS(app)

# VirtualBox is the supported hypervisor. VBOX_PATH can point to a non-standard
# VBoxManage binary; Ubuntu ISO and base-folder settings are optional.
VBOX_PATH = os.environ.get("VBOX_PATH") or shutil.which("VBoxManage")
UBUNTU_ISO_PATH = os.environ.get("UBUNTU_ISO_PATH", "")
VBOX_BASE_FOLDER = os.environ.get("VBOX_BASE_FOLDER", "")


def check_hypervisor():
    """Return the configured primary hypervisor, or None for mock mode."""
    return "virtualbox" if VBOX_PATH else None


def run_vbox(args, timeout=60):
    """Run VBoxManage and return its CompletedProcess, or an error message."""
    if not VBOX_PATH:
        return None, "VBoxManage was not found. Set VBOX_PATH to its executable."
    try:
        result = subprocess.run(
            [VBOX_PATH, *args], capture_output=True, text=True, timeout=timeout
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if result.returncode != 0:
        return None, result.stderr.strip() or result.stdout.strip() or "VBoxManage failed."
    return result, None


def parse_machine_readable(output):
    """Parse VBoxManage --machinereadable key/value output."""
    values = {}
    for line in output.splitlines():
        key, separator, value = line.partition("=")
        if separator:
            values[key] = value.strip().strip('"').replace('""', '"')
    return values


def get_vbox_vm_info(vm_name):
    result, error = run_vbox(["showvminfo", vm_name, "--machinereadable"])
    if error:
        return None, error
    return parse_machine_readable(result.stdout), None


@app.route("/")
def index():
    """Serve the frontend dashboard."""
    return render_template("dashboard.html")


@app.route("/api/vms", methods=["GET"])
def list_vms():
    """List all managed virtual machines."""
    if check_hypervisor() == "virtualbox":
        result, error = run_vbox(["list", "vms"])
        if error:
            return jsonify({"error": f"Could not list VirtualBox VMs: {error}"}), 503

        vms = []
        for name in re.findall(r'^"(.*)"\s+\{[^}]+\}$', result.stdout, re.MULTILINE):
            info, _ = get_vbox_vm_info(name)
            info = info or {}
            state = info.get("VMState", "unknown")
            state_map = {
                "running": "running",
                "paused": "paused",
                "saved": "saved",
                "poweroff": "shut down",
                "aborted": "shut down",
            }

            storage = "—"
            for key, disk_path in info.items():
                if not re.match(r"(?:SATA|IDE|SCSI|NVMe)-\d+-\d+$", key) or not disk_path or disk_path.lower() == "none":
                    continue
                medium, _ = run_vbox(["showmediuminfo", "disk", disk_path])
                if medium:
                    capacity = re.search(r"^Capacity:\s*(.+)$", medium.stdout, re.MULTILINE)
                    if capacity:
                        storage = capacity.group(1).strip()
                        break

            vms.append({
                "name": name,
                "state": state_map.get(state, state),
                "os": info.get("ostype", "—").replace("_", " "),
                "cpu": info.get("cpus", "—"),
                "ram": info.get("memory", "—"),
                "storage": storage,
            })
        return jsonify({"vms": vms, "source": "virtualbox"})

    # No VBoxManage installed: provide demo data without implying it is live.
    mock_vms = [
        {"name": "ubuntu-server-01", "state": "running", "os": "Ubuntu 22.04",
         "cpu": 2, "ram": "4096", "storage": "20GB"},
        {"name": "ubuntu-server-02", "state": "shut down", "os": "Ubuntu 22.04",
         "cpu": 2, "ram": "4096", "storage": "20GB"},
        {"name": "ubuntu-server-03", "state": "paused", "os": "Ubuntu 22.04",
         "cpu": 2, "ram": "4096", "storage": "20GB"},
    ]
    return jsonify({"vms": mock_vms, "source": "mock"})


@app.route("/api/vms", methods=["POST"])
def create_vm():
    """Create a new virtual machine."""
    data = request.get_json(silent=True) or {}
    vm_name = str(data.get("name", "")).strip()

    if not vm_name:
        return jsonify({"error": "VM name is required"}), 400

    if not re.match(r"^[a-zA-Z0-9_-]+$", vm_name):
        return jsonify({"error": "VM name must contain only alphanumeric characters, hyphens, or underscores"}), 400

    try:
        cpu = int(data.get("cpu", 2))
        ram = int(data.get("ram", 4096))
    except (TypeError, ValueError):
        return jsonify({"error": "CPU and RAM must be whole numbers"}), 400
    if not 1 <= cpu <= 32 or not 256 <= ram <= 65536:
        return jsonify({"error": "CPU must be 1–32 and RAM must be 256–65536 MB"}), 400

    storage_match = re.fullmatch(r"\s*(\d+)\s*(MB|GB|TB)?\s*", str(data.get("storage", "20GB")), re.I)
    if not storage_match:
        return jsonify({"error": "Storage must be a size such as 20480MB, 20GB, or 1TB"}), 400
    storage_size = int(storage_match.group(1))
    storage_unit = (storage_match.group(2) or "GB").upper()
    storage_mb = storage_size * {"MB": 1, "GB": 1024, "TB": 1024 * 1024}[storage_unit]
    if storage_mb < 1024:
        return jsonify({"error": "The virtual disk must be at least 1 GB"}), 400

    if not check_hypervisor():
        return jsonify({"error": "VBoxManage is not installed; no VM was created."}), 503

    if UBUNTU_ISO_PATH and not os.path.isfile(UBUNTU_ISO_PATH):
        return jsonify({"error": "UBUNTU_ISO_PATH does not point to a readable ISO file"}), 400

    properties, _ = run_vbox(["list", "systemproperties"])
    folder_match = re.search(r"^Default machine folder:\s*(.+)$", properties.stdout, re.MULTILINE) if properties else None
    base_folder = VBOX_BASE_FOLDER or (folder_match.group(1).strip() if folder_match else os.path.expanduser("~/VirtualBox VMs"))

    create_args = ["createvm", "--name", vm_name, "--ostype", "Ubuntu_64", "--register", "--basefolder", base_folder]
    result, error = run_vbox(create_args)
    if error:
        return jsonify({"error": f"VirtualBox could not create the VM: {error}"}), 400

    disk_path = os.path.join(base_folder, vm_name, f"{vm_name}.vdi")
    commands = [
        ["modifyvm", vm_name, "--memory", str(ram), "--cpus", str(cpu), "--nic1", "nat"],
        ["storagectl", vm_name, "--name", "SATA Controller", "--add", "sata", "--controller", "IntelAhci"],
        ["createmedium", "disk", "--filename", disk_path, "--size", str(storage_mb), "--format", "VDI"],
        ["storageattach", vm_name, "--storagectl", "SATA Controller", "--port", "0", "--device", "0", "--type", "hdd", "--medium", disk_path],
    ]
    if UBUNTU_ISO_PATH:
        commands.append([
            "storageattach", vm_name, "--storagectl", "SATA Controller", "--port", "1",
            "--device", "0", "--type", "dvddrive", "--medium", UBUNTU_ISO_PATH,
        ])

    for command in commands:
        _, error = run_vbox(command)
        if error:
            run_vbox(["unregistervm", vm_name, "--delete"])
            return jsonify({"error": f"VM setup failed and was rolled back: {error}"}), 500

    return jsonify({
        "vm_name": vm_name,
        "status": "created",
        "hypervisor": "virtualbox",
        "note": "Ubuntu 22.04 installer attached." if UBUNTU_ISO_PATH else "VM and virtual disk created. Attach an Ubuntu 22.04 ISO to install the guest OS.",
    }), 201


@app.route("/api/vms/<vm_name>", methods=["GET"])
def get_vm(vm_name):
    """Get details of a specific VM."""
    if check_hypervisor() == "virtualbox":
        info, error = get_vbox_vm_info(vm_name)
        if error:
            return jsonify({"error": f"Could not read VM '{vm_name}': {error}"}), 404
        return jsonify({
            "vm_name": vm_name,
            "state": info.get("VMState", "unknown"),
            "os": info.get("ostype", "unknown").replace("_", " "),
            "cpu": info.get("cpus"),
            "ram": info.get("memory"),
            "source": "virtualbox",
        })

    # Fall back to mock data (universal fallback)
    return jsonify({
        "vm_name": vm_name,
        "os": "Ubuntu 22.04",
        "cpu": 2,
        "ram": "4096",
        "storage": "20GB",
        "state": "running",
        "source": "mock"
    })


@app.route("/api/vms/<vm_name>/power", methods=["POST"])
def power_vm(vm_name):
    """Power action on a VM (on, off, restart, suspend)."""
    data = request.get_json(silent=True) or {}
    action = str(data.get("action", "")).lower()

    if action not in ("on", "off", "restart", "suspend"):
        return jsonify({"error": "Invalid action. Use: on, off, restart, suspend"}), 400

    if check_hypervisor() == "virtualbox":
        if action == "on":
            command = ["startvm", vm_name, "--type", "headless"]
        else:
            operation = {"off": "acpipowerbutton", "restart": "reset", "suspend": "savestate"}[action]
            command = ["controlvm", vm_name, operation]
        result, error = run_vbox(command)
        if error:
            return jsonify({"error": f"VirtualBox power action failed: {error}"}), 400
        return jsonify({
            "vm_name": vm_name,
            "action": action,
            "result": result.stdout.strip() or "Command completed.",
            "source": "virtualbox",
        })

    return jsonify({"error": "VBoxManage is not installed; no VM power operation was performed."}), 503


@app.route("/api/vms/<vm_name>", methods=["PUT"])
def update_vm(vm_name):
    """Update VM configuration (CPU, RAM)."""
    data = request.get_json(silent=True) or {}
    cpu = data.get("cpu")
    ram = data.get("ram")
    if cpu is None and ram is None:
        return jsonify({"error": "Provide at least one setting to update: cpu or ram."}), 400
    try:
        cpu = int(cpu) if cpu is not None else None
        ram = int(ram) if ram is not None else None
    except (TypeError, ValueError):
        return jsonify({"error": "CPU and RAM must be whole numbers."}), 400
    if cpu is not None and not 1 <= cpu <= 32:
        return jsonify({"error": "CPU must be between 1 and 32."}), 400
    if ram is not None and not 256 <= ram <= 65536:
        return jsonify({"error": "RAM must be between 256 and 65536 MB."}), 400
    if not check_hypervisor():
        return jsonify({"error": "VBoxManage is not installed; no VM settings were changed."}), 503

    info, error = get_vbox_vm_info(vm_name)
    if error:
        return jsonify({"error": f"Could not read VM '{vm_name}': {error}"}), 404
    if info.get("VMState", "").lower() != "poweroff":
        return jsonify({"error": "Power off the VM before changing CPU or RAM."}), 409

    command = ["modifyvm", vm_name]
    if ram is not None:
        command.extend(["--memory", str(ram)])
    if cpu is not None:
        command.extend(["--cpus", str(cpu)])
    _, error = run_vbox(command)
    if error:
        return jsonify({"error": f"VirtualBox could not update the VM: {error}"}), 400
    return jsonify({"vm_name": vm_name, "updated": {"cpu": cpu, "ram": ram}, "status": "updated"})


@app.route("/api/vms/<vm_name>", methods=["DELETE"])
def delete_vm(vm_name):
    """Delete a virtual machine after confirmation."""
    if vm_name.strip().casefold() == "ubuntu":
        return jsonify({"error": "The Ubuntu VM is protected and cannot be deleted."}), 403
    if not check_hypervisor():
        return jsonify({"error": "VBoxManage is not installed; no VM was deleted."}), 503
    _, error = run_vbox(["unregistervm", vm_name, "--delete"])
    if error:
        return jsonify({"error": f"VirtualBox could not delete the VM: {error}"}), 400
    return jsonify({"vm_name": vm_name, "status": "deleted", "source": "virtualbox"})


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)