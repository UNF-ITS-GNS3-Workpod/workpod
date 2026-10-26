# Student Workpods
## Overview
Web-based environment for managing isolated student workspaces using Kubernetes. Administrators can manage student accounts and their workspaces through a web portal, while students access their assigned environments for coursework and practical exercises.

## Features
* Web-based admin and student dashboards
* Student account management
* Kubernetes-based student workspaces
* Workspace lifecycle management
* SQLite-backed account storage
* GNS3 integration for network lab environments
* Web-based, isolated terminals

## Architecture

## Technology Stack
* Python and Flask
* SQLite
* Kubernetes and kubectl
* Docker
* GNS3
* HTML, CSS, and JavaScript

## Prerequisites
Type

## Installation and Configuration
Type

## Usage
### Accessing Admin Dashboard
Users will need to have an admin account. Admin account creation currently does not have a web-based option.
### Student Account Creation
Web-based. From admin dashboard, click "+ Add Student" and enter student's credentials. If there are no errors, backend will automatically use the next available namespace for the student. The namespace will be assigned four (4) VMs and the new student should appear on the admin dashboard.

## Testing and Verification

## Troubleshooting
Type

## Limitations and Future Improvements
### Limitations
* SSO is not implemented.
### Future Improvements
* Web-based admin account creation
* Monitoring feature for admin dashboard (monitor CPU, memory, pod status, etc.)
* Audit logs for admin dashboard (login history, terminal sessions, errors, etc.)

## Project Status
Type

*Created by: Danielle Graham, Computer Science student and UNF ITS Systems Engineering Intern at the University of North Florida*
