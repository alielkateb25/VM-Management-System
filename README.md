# VirtualBox VM Management Platform

A Flask dashboard for managing local VirtualBox virtual machines through `VBoxManage`. VirtualBox is the primary and supported hypervisor; VMware integration is out of scope.

## Project Overview

This mini-project provides a web interface to list, create, configure, power-manage, and delete VirtualBox VMs. The backend invokes the host's `VBoxManage` executable. When it is unavailable, the dashboard displays clearly labeled demo data and VM-changing operations are disabled.

## Main Objectives

- Create a new VirtualBox VM for Ubuntu 22.04, optionally booting from an installer ISO
- Display existing VMs and their name, operating system, CPU, RAM, storage, and state
- Modify CPU and memory while the VM is powered off
- Start, shut down, reboot, and delete VMs through the dashboard
- Provide a simple web interface for these operations

**Safety rule:** the VM named `Ubuntu` is protected from deletion in both the dashboard and API. Other VMs can be deleted after confirmation.

## Technical Requirements

- **Hypervisor**: Oracle VirtualBox, managed with `VBoxManage`
- **Guest operating system**: Ubuntu 22.04 LTS
- **Web application**: Flask-based Python backend with HTML/JavaScript frontend
- **VirtualBox integration**: `VBoxManage` subprocess calls
- **Containerization**: Docker with Dockerfile and docker-compose.yml
- **Version control**: Git and GitHub

## Project Structure

```
vm-management-platform/
├── backend/
│   └── app.py              # Flask REST API backend
├── frontend/
│   ├── static/
│   │   └── css/
│   │       └── dashboard.css # Responsive dashboard styling
│   └── templates/
│       └── dashboard.html  # Frontend dashboard UI
├── Dockerfile              # Application image build definition
├── docker-compose.yml      # Service orchestration
├── .env.example           # Environment variables example
├── requirements.txt       # Python dependencies
└── README.md              # This file
```

## Prerequisites

- Docker (Docker Engine & Docker Compose)
- Python 3.12+ (if running outside Docker)
- VirtualBox installed on the same host as the Flask backend
- An Ubuntu 22.04 ISO if you want newly created VMs to boot into the installer

## Installation & Execution

### Native VirtualBox integration (recommended)

1. Clone the repository and navigate to the project directory:
   ```bash
   git clone <repository-url>
   cd vm-management-platform
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Optionally configure the VirtualBox executable, machine folder, and Ubuntu ISO. These environment variables are read by the backend:
   ```bash
   export VBOX_PATH="$(command -v VBoxManage)"
   export UBUNTU_ISO_PATH="$HOME/Downloads/ubuntu-22.04.5-live-server-amd64.iso"
   # Optional: export VBOX_BASE_FOLDER="$HOME/VirtualBox VMs"
   ```

4. Start the backend server:
   ```bash
   cd backend
   python app.py
   ```

5. Open `http://localhost:5000`.

The Flask process must run as the desktop user whose VirtualBox VMs you intend to manage. If `VBoxManage` is missing, the app uses demo data; it does not perform VM operations.

### Docker

`docker-compose up --build` runs the web application, but the default container does not have access to the host's VirtualBox installation, kernel driver, or user VM registry. Use the native setup above for real VM management. Do not assume Docker mode can control host VMs without explicitly configuring and securing that access.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/vms` | List all managed virtual machines |
| POST | `/api/vms` | Create a new virtual machine |
| GET | `/api/vms/{name}` | Get details of a specific VM |
| PUT | `/api/vms/{name}` | Update VM configuration (CPU, RAM) |
| DELETE | `/api/vms/{name}` | Delete a virtual machine |
| POST | `/api/vms/{name}/power` | Power action (on, off, restart, suspend) |

## VM Operations

### Creating a VM

- Send a POST request to `/api/vms` with JSON body:
  ```json
  {
    "name": "ubuntu-server-01",
    "cpu": 2,
    "ram": 4096,
    "storage": "20GB"
  }
  ```

### Listing VMs

- Send a GET request to `/api/vms`
- Returns VM name, state, OS, CPU, RAM, and storage information

### Power Management

- POST `/api/vms/{name}/power` with JSON body:
  ```json
  { "action": "on" }
  ```
  Supported actions: `on`, `off`, `restart`, `suspend`

### Updating VM Configuration

- PUT `/api/vms/{name}` with optional `cpu` and/or `ram` fields
- VirtualBox CPU and RAM changes require the VM to be powered off; the API rejects updates while it is running or saved.

### Deleting a VM

- DELETE `/api/vms/{name}`
- Requires dashboard confirmation; the `Ubuntu` VM is always denied by the backend

## Docker Configuration

### Dockerfile

The `Dockerfile` builds a Python 3.12 slim image that:
1. Installs OS dependencies
2. Creates an app user
3. Installs Python dependencies from `requirements.txt`
4. Copies backend and frontend code
5. Exposes port 5000
5. Runs the Flask backend API

### docker-compose.yml

The `docker-compose.yml` defines the `backend` service on port 5000, with volume mounting for development and `unless-stopped` restart policy.

## Development

### Adding New Features

1. Modify the backend `app.py` to add new API endpoints
2. Update the frontend `dashboard.html` to provide UI controls
3. Rebuild and restart: `docker-compose up --build`

### Testing VM Operations

The platform uses demo data when `VBoxManage` is not available. To test with VirtualBox, run the backend natively with the same Linux account that owns the VMs, then verify the list and state in the dashboard. Creating a VM allocates a dynamic VDI and attaches the ISO specified by `UBUNTU_ISO_PATH` (if set); otherwise, attach an Ubuntu ISO in VirtualBox before installing the guest OS.

## Deployment

For production deployment:

1. Build the Docker image: `docker build -t vm-management-platform .`
2. Run it with `docker run -p 5000:5000 vm-management-platform` or `docker-compose up -d` for the web UI/API.
3. Configure VirtualBox access separately before expecting real VM operations; the default container is not connected to the host hypervisor.
4. Restrict access to the dashboard because deleting other VMs irreversibly removes their registered VMs and disks. The `Ubuntu` VM remains protected by the backend.

## Repository Requirements

- Include a Dockerfile that explains how the application image is built
- Include a valid YAML configuration file (docker-compose.yml)
- Publish source code and documentation to a GitHub repository
- The README.md must explain the project, prerequisites, configuration, installation, execution, and how to test VM operations
- Do not upload passwords, API tokens, private keys, or other credentials to GitHub