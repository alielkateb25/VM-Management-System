# VirtualBox VM Management Platform

A Flask dashboard for managing local VirtualBox virtual machines through `VBoxManage`. VirtualBox is the supported hypervisor; VMware integration is out of scope.

## Features

- List, create, configure, power-manage, and delete VirtualBox VMs
- Select a guest OS profile, CPU, RAM, virtual disk size, firmware, and network adapter when creating a VM
- Edit CPU, RAM, guest OS, firmware, network adapter, and installer ISO while a VM is powered off
- Upload installer ISO images directly in the dashboard and attach or eject them without opening VirtualBox
- Use clearly labeled demo VM data when `VBoxManage` is not available; VM-changing operations remain disabled in that mode
- Protect the VM named `Ubuntu` from deletion in both the UI and API

## Requirements

- Python 3.12+ (or Docker)
- VirtualBox installed on the same host as Flask for real VM management
- An installer ISO if you want to install a guest OS

## Installation and execution

### Native VirtualBox integration (recommended)

1. Install the Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Optionally configure VirtualBox and ISO storage. The upload directory defaults to `backend/instance/isos`; uploaded images are limited to 10 GB by default.
   ```bash
   export VBOX_PATH="$(command -v VBoxManage)"
   export ISO_STORAGE_DIR="$HOME/.local/share/vm-management-platform/isos"
   # Optional legacy fallback ISO used when no uploaded image is selected:
   export UBUNTU_ISO_PATH="$HOME/Downloads/ubuntu-22.04.5-live-server-amd64.iso"
   # Optional: export VBOX_BASE_FOLDER="$HOME/VirtualBox VMs"
   ```
3. Start the server from the repository root:
   ```bash
   python backend/app.py
   ```
4. Open `http://localhost:5000`.

Run Flask as the desktop account that owns the VirtualBox VMs. The process must be able to read uploaded ISO files. Set `MAX_ISO_UPLOAD_MB` to adjust the maximum upload size.

### Docker

`docker-compose up --build` runs the web application and persists uploaded ISOs in `./data/isos`. The default container does not have access to the host's VirtualBox installation, kernel driver, or VM registry, so use the native setup for real VM operations. Do not assume Docker mode can control host VMs without explicitly configuring and securing that access.

## Creating and editing VMs

The create form provides guest OS profiles for Ubuntu, Debian, Fedora, Red Hat, Windows 10, Windows 11, and generic Linux (all 64-bit). It also includes BIOS/EFI firmware and NAT, bridged, host-only, internal, or disconnected networking.

To install an operating system, select the ISO control and choose an existing upload, or select a `.iso` file to upload it directly from the dashboard. The upload is stored on the Flask host and then becomes available in the ISO selector. When editing a powered-off VM, choose **Keep current installer**, **Eject installer ISO**, or an uploaded ISO.

VirtualBox's default machine folder and the Flask host must have access to the uploaded ISO path. The app does not stream the ISO into the VM; it stores the file on the same host where the VBoxManage process runs.

## API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/vms` | List VMs |
| POST | `/api/vms` | Create a VM |
| GET | `/api/vms/{name}` | Get VM details |
| PUT | `/api/vms/{name}` | Update VM profile and/or installer ISO |
| DELETE | `/api/vms/{name}` | Delete a VM |
| POST | `/api/vms/{name}/power` | Start, stop, restart, or suspend |
| GET | `/api/isos` | List uploaded ISO images |
| POST | `/api/isos` | Upload an ISO using multipart field `iso` |

### Create request example

```json
{
  "name": "ubuntu-server-01",
  "cpu": 2,
  "ram": 4096,
  "storage": "20GB",
  "os_type": "Ubuntu_64",
  "firmware": "bios",
  "network": "nat",
  "iso_name": "ubuntu-24.04.iso"
}
```

The `os_type`, `firmware`, `network`, and `iso_name` fields are optional; uploaded ISO names can be obtained from `GET /api/isos`. If no uploaded ISO is selected, the optional legacy `UBUNTU_ISO_PATH` is used.

For `PUT /api/vms/{name}`, send any of `cpu`, `ram`, `os_type`, `firmware`, `network`, and `iso_name`. Use an uploaded ISO filename to attach it, an empty `iso_name` to eject the current ISO, or omit `iso_name` to leave it unchanged. The dashboard's **Keep current installer** choice omits changes to the attached ISO.

Power actions are `on`, `off`, `restart`, and `suspend`. VM configuration and installer media updates require the VM to be powered off.

## Docker configuration

The Dockerfile builds a Python 3.12 slim image. Compose maps the application to port 5000 and mounts `./data/isos` for persistent uploads. Docker mode is suitable for the dashboard/API, but needs additional host VirtualBox access configuration before it can manage real VMs.

## Safety

Restrict access to this dashboard to trusted users. Deleting a VM permanently removes its registered virtual disks. ISO images consume disk space on the machine running Flask; remove unused files from the configured ISO storage directory when appropriate.
