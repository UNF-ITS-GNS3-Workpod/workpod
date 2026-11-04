# Student Workpods Development Planning Phases
*Some phases were not completed in chronological order.*
## Phase 1: Architecture and Planning
### Goal
Kubernetes environment creation.
* student001: vm1, vm2, vm3, vm4
### Deliverables
* local kubernetes cluster
* test container deployment
* namespace structure
### Example
* student001: vm1, vm2, vm3, vm4
* verify: kubectl get pods
  * gets all four pods
### Output
Containers deploy successfully.

## Phase 2: Student Environment Image
### Goal
Create the VM replacement.
* build docker image containing
  * bash
  * vim
  * nano
  * git
  * python
  * networking tools
  * any course software (if needed)
### Example Image
* work-pod base:latest
* verifyL kubectl exec
  * opens a shell
### Output
Standardized environment creation.

## Phase 3: Automated Student Provisioning
### Goal
Eliminate manual pod creation.
* build: *Student Template* that automatically creates:
  * student001-vm1
  * student001-vm2
  * student001-vm3
  * student001-vm4
### Possible Methods
* helmchart
* deployment script
* kubernetes manifests
### Output
New students created automatically.

## Phase 4: Browser Terminal Proof of Concept
### Goal
Connect browser to pod shell.
### Implement
browser --> websocket --> backend --> kubectl exec --> pod
### Use
xterm.js
* for terminal rendering
* verify:
  * open browser
  * type commands
  * commands execute inside container
 ### Output
![Student Workpod Browser Terminal](StudentWorkpodBrowserTerminal.png)

## Phase 5: Dashboard UI
### Goal
Give students one place to access everything.
### Example
Workpod Student Dashboard
     [vm1][vm2]
     [vm3][vm4]
* *when clicked*
  * vm1 --> terminal 1
  * vm2 --> terminal 2
  * vm3 --> terminal 3
  * vm4 --> terminal 4
### Output
Functioning Dashboard (makes it easier on users).

## Phase 6: Authentication
### Goal
Single connection URL for all students.
### My Job
authentication layer --> user session --> student resources
### Future Improvements
University SSO (more secure).

## Phase 7: Student Isolation
### Goal
Ensure students only access their **own** resources.
### Rules
* student001 can access: student001-vm1 through vm4
* student002 can access: student002-vm1 through vm4
* student001 **CANNOT** access student002 resources (this applies for all students past students 001 and 002 as well).
verify:
* authentication checks
* backend restrictions
* namespace isolation
### Output
Multi-student security verified.

## Phase 8: Deployment and Hosting (NOT IMPLEMENTED)
### Goal
Move beyond local testing.
* deploy: ingress, TLS, DNS, domain
### Example
https://workpods.unf.edu
verify: external access, https, authentication
### Output
Production-ready deployment.

## Phase 9: Live Kubernetes Dashboard
*Purely aesthetic; an addition to Phase 5.*
### Goal
Create an aesthetically pleasing dashboard that's simple enough for students to work through.
### Output
![Student Workpod Dashboard](StudentWorkpodDashboard.png)

## Phase 10: Admin Features
### Features
* student management
  * create student
  * delete student
  * reset pods
    * can reset all 4 pods
    * can reset 1 to many pods
### Output
![Admin Dashboard](AdminDashboard.png)

## Phase 11: GNS3 Incorportation
### Goal
Allowing GNS3 to be an option for the students rather than **just** the web-based terminals.
### Backend
GNS3 projects are created automatically with student account creation. Student accesses their individual GNS3 project by clicking either the GNS3 button on their dashboard or the GNS3 navigation button located on the web-based terminal page. When the student clicks the button, it only takes them to **their** designated project.
### Output
![GNS3 Student Workpod](GNS3StudentWorkpod.png)
