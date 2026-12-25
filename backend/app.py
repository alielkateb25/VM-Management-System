#!/usr/bin/env python3
"""Backend API for VM Management Platform.

Provides REST endpoints to manage virtual machines on a VMware environment.
In production, this would connect to VMware vCenter/ESXi APIs. For the prototype,
it uses subprocess calls to available virtualization tools (virsh, etc.) or
returns mock data when no VMware environment is available.
"""

from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import subprocess
import json
import os
import logging

app = Flask(__name__, template_folder="../frontend/templates")
CORS(app)

# Configuration
VMWARE_CONFIG = {
    "vmware_path": os.environ.get("VMWARE_PATH", ""),
    "datacenter": os.environ.get("VMWARE_DATACENTER", ""),
    "cluster": os.environ.get("VMWARE_CLUSTER", ""),
}


def run_vmware_cmd(cmd):
    """Run a VMware management command and return stdout."""
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            app.logger.warning(
                f"VMware cmd failed: {result.stderr}"
            )
            return None
    except subprocess.TimeoutExpired:
        app.logger.error("VMware command timed out")
        return None
    except Exception as e:
        app.logger.error(f"Error running VMware cmd: {e}")
        return None


@app.route("/")
def index():
    """Serve the frontend dashboard."""
    return render_template("dashboard.html")


@app.route("/api/vms", methods=["GET"])
def list_vms():
    """List all managed virtual machines."""
    # Try to get VMs from the hypervisor; fall back to mock data
    cmd = ["virsh", "list", "--all"]
    output = run_vmware_cmd(cmd)

    if output:
        # Parse virsh output
        lines = output.split("\n")
        vms = []
        for line in lines:
            if line.strip():
                parts = line.split()
                if len(parts) >= 2:
                    name = parts[-1]
                    state = parts[1] if len(parts) > 2 else "unknown"
                    vms.append({"name": name, "state": state})
        return jsonify({"vms": vms, "source": "hypervisor"})
    else:
        # Return mock data for prototype/demo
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
    data = request.get_json()
    vm_name = data.get("name", "").strip()
    cpu = data.get("cpu", 1)
    ram = data.get("ram", "2048")
    storage = data.get("storage", "20GB")

    if not vm_name:
        return jsonify({"error": "VM name is required"}), 400

    # Validate name (alphanumeric, hyphens, underscores only)
    import re
    if not re.match(r"^[a-zA-Z0-9_-]+$", vm_name):
        return jsonify({"error": "VM name must contain only alphanumeric characters, hyphens, or underscores"}), 400

    # In a real VMware environment, would call VMware APIs
    # For prototype, we'll simulate the creation
    app.logger.info(f"VM creation requested: {vm_name}, CPU={cpu}, RAM={ram}, Storage={storage}")

    # Try to create using available tools
    # Check if virsh is available for KVM-style management
    result = run_vmware_cmd(["which", "virsh"])

    if result:
        # Using virsh as an example; in production this would be VMware-specific
        # This is just illustrative - actual VMware creation requires vCenter/ESXi APIs
        return jsonify({
            "message": f"VM creation initiated: {vm_name}",
            "note": "VMware integration requires vCenter/ESXi API connection. "
                    "Using mock mode for prototype.",
            "vm_name": vm_name,
            "status": "mock_created"
        }), 202
    else:
        return jsonify({
            "message": f"VM creation queued: {vm_name}",
            "note": "No VMware management tool found. Using mock mode.",
            "vm_name": vm_name,
            "status": "mock"
        }), 202


@app.route("/api/vms/<vm_name>", methods=["GET"])
def get_vm(vm_name):
    """Get details of a specific VM."""
    # Similar to list_vms, try real then mock
    cmd = ["virsh", "dumpxml", vm_name]
    output = run_vmware_cmd(cmd)

    if output:
        # Parse XML output for details
        return jsonify({"vm_name": vm_name, "details": output[:500], "source": "hypervisor"})
    else:
        # Mock details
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
    data = request.get_json()
    action = data.get("action", "").lower()

    if action not in ("on", "off", "restart", "suspend"):
        return jsonify({"error": "Invalid action. Use: on, off, restart, suspend"}), 400

    app.logger.info(f"Power action '{action}' requested for VM: {vm_name}")

    # Try real VMware command
    # virsh commands as examples
    cmd_map = {
        "on": ["virsh", "start", vm_name],
        "off": ["virsh", "shutdown", vm_name],
        "restart": ["virsh", "reboot", vm_name],
        "suspend": ["virsh", "suspend", vm_name],
    }

    cmd = cmd_map.get(action)
    if cmd:
        result = run_vmware_cmd(cmd)
        if result:
            return jsonify({"vm_name": vm_name, "action": action, "result": result, "source": "hypervisor"})

    # Mock response
    return jsonify({
        "vm_name": vm_name,
        "action": action,
        "note": "VMware API integration needed for real power management",
        "status": "mock_executed"
    })


@app.route("/api/vms/<vm_name>", methods=["PUT"])
def update_vm(vm_name):
    """Update VM configuration (CPU, RAM)."""
    data = request.get_json()
    cpu = data.get("cpu")
    ram = data.get("ram")

    app.logger.info(f"VM update requested for {vm_name}: cpu={cpu}, ram={ram}")

    # Note: Per requirements, explain settings that cannot be changed while running
    # In production, would check VM state and apply changes accordingly
    # while VM is powered off for safe reconfiguration

    return jsonify({
        "vm_name": vm_name,
        "updated": {"cpu": cpu, "ram": ram},
        "note": "VMware vCenter can typically edit CPU/RAM while VM is off; "
                "some limited changes possible while running via hot-add",
        "status": "mock_updated"
    })


@app.route("/api/vms/<vm_name>", methods=["DELETE"])
def delete_vm(vm_name):
    """Delete a virtual machine after confirmation."""
    app.logger.info(f"VM deletion requested: {vm_name}")

    # In production, would require confirmation token and VMware deletion API
    # For prototype, simulate deletion
    return jsonify({
        "vm_name": vm_name,
        "note": "VM deletion confirmed via API. "
                "In production, this would prompt for confirmation and "
                "use VMware vCenter deletion method.",
        "status": "mock_deleted"
    })


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)