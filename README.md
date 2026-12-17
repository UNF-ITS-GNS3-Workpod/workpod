# Student Workpods
A web-based environment for managing isolated student workspaces using Kubernetes, Docker, and GNS3. Workpod provides administrators with tools to manage student accounts and workspaces while giving students access to their own virtual lab environments through a web portal.

## Overview
Workpod automates the creation and management of individual student environments. Each student receives a dedicated Kubernetes namespace and a separate GNS3 network topology containing four Docker-based virtual machines connected through a virtual switch.

Student network environments are isolated from one another, allowing students to complete networking exercises without interfering with other students' environments.

## Features
* Web-based administrator and student dashboards
* Student account creation and management
* Automated Kubernetes namespace provisioning
* Dedicated GNS3 project creation for each student
* Four Docker-based virtual machines per student topology
* Individual private subnets and static IP assignments
* Network isolation between student environments
* Persistent storage of student accounts and network assignments using SQLite
* GNS3 integration for network lab management
* Web-based terminal access to student environments

## Technology Stack
* Python / Flask (backend and web application)
* SQLite (account and network assignment storage)
* Kubernetes (student workspace organization)
* Kubectl (Kubernetes management)
* Docker (Containerized virtual machines)
* GNS3 (network topology management)
* HTML, CSS, and JavaScript (user interface)

## Architecture
Workpod consists of three primary components:
1. Web Portal: Provides administrator and student dashboards for managing and accessing workspaces.
2. Kubernetes: Creates and manages isolated student namespaces and associated resources.
3. GNS3: Provides individual network topologies containing four Docker VMs and a virtual switch.
Each student receives an independently provisioned network environment. Subnet allocations and VM IP assignments are stored in the Workpod database so that network configurations can be retrieved later.

## Prerequisites
The deployment environment requires:
* Linux-based host environment
* Python 3
* Docker
* Kubernetes cluster
* kubectl
* GNS3 server (version 2.2.63 was used during development)
* Access to the GNS3 API
Additional configuration may be required depending on the deployment environment.

## Installation and Configuration
1. **Clone the repository:**
```
git clone https://github.com/UNF-ITS-GNS3-Workpod/workpod.git
cd workpod
```
2. **Configure GNS3 credentials:** Before deploying Workpod, configure the Kubernetes Secret used by the portal to access GNS3. Update manifests/gns3-secret.yaml with the appropriate deployment credentials. The public repository intentionally contains placeholder values. *Never commit actual passwords, tokens, or other credentials to the repository.*
3. **Configure the deployment:** Review the Kubernetes manifests and configuration files before deployment. Update environment-specific settings, including GNS3 connectivity and storage configuration, as needed.
4. **Deploy Workpod:** Apply the required Kubernetes manifests to the target cluster and verify that the Workpod management portal deployment is running. Deployment procedures may vary depending on the host and Kubernetes environment.

## Usage
### Admin Dashboard
Administrators use the Workpod portal to manage student accounts and their assigned workspaces. Admin account creation is currently performed outside the web portal.
### Student Account Creation
From the administrator dashboard:
1. Select Add Student.
2. Enter the student's account credentials.
3. Submit the form to provision the student's environment.

Workpod automatically:
* Creates a dedicated Kubernetes namespace.
* Creates a separate GNS3 project from the configured template.
* Allocates a private subnet for the student.
* Assigns static IP addresses to the four virtual machines.
* Stores the student's network assignments in the SQLite database.

The new student should then appear on the administrator dashboard.
### Student Dashboard
Students can access their assigned workspace through the student dashboard. The dashboard provides access to the student's GNS3 network environment and available workspace tools.

## GNS3 Network Environment
Each student receives a topology containing:
* VM1
* VM2
* VM3
* VM4
* Switch1
Each VM receives an assigned static IP address within the student's private subnet. VMs can communicate within their own student topology. Network isolation prevents communication between separate student environments.

## Testing and Verification
The following functionality was tested during development:
* Automated student account creation.
* Individual Kubernetes namespace provisioning.
* Separate GNS3 project creation for multiple students.
* Unique subnet allocation and static IP assignment.
* Communication between VMs within the same student topology.
* Network isolation between different student topologies.
* Persistence of network assignments in the Workpod database.
* GNS3 dashboard integration.
End-to-end networking tests were completed using two separate student environments.

## Limitations and Future Improvements
### Current Limitations
* Single Sign-on (SSO) is not implemented.
* Admin account creation does not have a web-based interface.
* GNS3 server authentication is currently disabled and requires security review before production use.
* Deployment configuration may require environment-specific adjustments.
### Future Improvements
* Web-based admin account creation.
* Single sign-on integration.
* Admin monitoring dashboard (CPU, memory, pod status, and resource usage).
* Audit logs for admin actions, login history, and terminal sessions.
* Expanded workspace monitoring and management capabilities.

## Project Status
Workpod has developed as a student workspace management and network lab provisioning project.

The repository is provided for continued development, deployment, and maintenance by the University of North Florida's ITS team.

*Created by: Danielle Graham, Computer Science alumni and past UNF ITS Systems Engineering Intern at the University of North Florida*
