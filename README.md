# VM Management Platform

A web-based platform for managing virtual machines hosted on a VMware environment.

## Project Overview

This mini-project designs and develops a simple web-based platform that helps an administrator manage virtual machines (VMs) hosted on a VMware environment. The platform is containerized using Docker and provides a user-friendly interface for VM operations.

## Main Objectives

- Create a new virtual machine based on an Ubuntu 22.04 template or installation image
- Display the list of existing virtual machines and their main information (name, operating system, CPU, RAM, storage, and status)
- Modify the configuration of a VM when supported by the VMware environment (for example, CPU and memory)
- Start, shut down, reboot, and delete a virtual machine
- Provide a simple and user-friendly interface for performing these operations

## Technical Requirements

- **Guest operating system**: Ubuntu 22.04 LTS
- **Web application**: Flask-based Python backend with HTML/JavaScript frontend
- **VMware integration**: Subprocess calls to VMware tools (virsh) or VMware APIs
- **Containerization**: Docker with Dockerfile and docker-compose.yml
- **Version control**: Git and GitHub

## Project Structure

```
vm-management-platform/
├── backend/
│   └── app.py              # Flask REST API backend
├── frontend/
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
- Network access to VMware environment (if using real integration)

## Installation & Execution

### Using Docker (recommended)

1. Clone the repository and navigate to the project directory:
   ```bash
   git clone <repository-url>
   cd vm-management-platform
   ```

2. Build and start the application:
   ```bash
   docker-compose up --build
   ```

3. Access the platform at `http://localhost:5000`

### Running without Docker

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start the backend server:
   ```bash
   cd backend
   python app.py
   ```

3. Open your browser and visit `http://localhost:5000`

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
- Note: Some VMware settings cannot be changed while the VM is running

### Deleting a VM

- DELETE `/api/vms/{name}`
- Requires confirmation step to prevent accidental removal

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

The platform uses mock data when no VMware hypervisor is detected. To test with real VMware:

1. Ensure `virsh` or VMware CLI tools are installed
2. Set `VMWARE_PATH` environment variable
3. Connect to a valid VMware domain/cluster

## Deployment

For production deployment:

1. Build the Docker image: `docker build -t vm-management-platform .`
2. Run the container: `docker run -p 5000:5000 vm-management-platform`
3. Or use docker-compose: `docker-compose up -d`
4. Configure environment variables via `.env` file or Docker runtime flags
5. Ensure firewall rules allow port 5000 access

## Repository Requirements

- Include a Dockerfile that explains how the application image is built
- Include a valid YAML configuration file (docker-compose.yml)
- Publish source code and documentation to a GitHub repository
- The README.md must explain the project, prerequisites, configuration, installation, execution, and how to test VM operations
- Do not upload passwords, API tokens, private keys, or other credentials to GitHub