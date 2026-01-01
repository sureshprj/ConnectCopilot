
project_docs = """# ConnectCopilot — End User Guide (Admin & Remote Users)

**Product:** ConnectCopilot  
**Version:** 1.0 (Draft)  
**Last updated:** 2025-12-29  

**Contact:** Suresh  
**Email:** sureshkumarkgm@gmail.com  
**Phone:** 8347384834  

---

## Table of contents
1. [What is ConnectCopilot?](#what-is-connectcopilot)
2. [Key features](#key-features)
3. [Core concepts](#core-concepts)
4. [Roles & permissions](#roles--permissions)
5. [User status rules](#user-status-rules)
6. [Admin guide](#admin-guide)
7. [Remote user guide](#remote-user-guide)
8. [Active sessions & session history](#active-sessions--session-history)
9. [Troubleshooting](#troubleshooting)
10. [Best practices](#best-practices)
11. [Glossary](#glossary)

---

## What is ConnectCopilot?

ConnectCopilot is a **multi-tenant remote access platform** that helps organizations securely manage access to:

- **Gateways** (entry points)
- **Devices/Assets** behind those gateways
- **Access Methods** for each device (**SSH / RDP / WebApp**)

Access is controlled using **Access Groups**. Remote users can only connect to assets that are included in groups they belong to. All access is tracked using **Sessions** (for **Active Sessions** and **Session History**).

---

## Key features

### Multi-tenant workspace
- Each tenant (organization/workspace) is isolated.
- Users, gateways, devices, access groups, and sessions are scoped to one tenant.

### Inventory management
- Register gateways with status (**up / down / unknown**).
- Add devices under gateways with status (**up / down / unknown**).
- Configure multiple access methods for each device.

### Access control using Access Groups
- Admin creates **Access Groups**.
- Admin assigns **remote users** to groups.
- Admin assigns **assets** (access methods) to groups.
- Admin can access all groups by default (within the tenant).

### Session tracking
- Remote user creates a session when connecting to an asset.
- Admin monitors **Active Sessions** (currently running).
- Admin reviews **Session History** (completed/terminated/failed).

### User management
- Admin can set user status to: **active / inactive / blocked**
- Admin can **block remote users** (admin users cannot be blocked).

---
""" """
## Core concepts

### Tenant (workspace / organization)
A tenant is your isolated workspace in ConnectCopilot. Nothing is shared across tenants.

### Gateway
A gateway is an entry point inside a tenant.

**Gateway fields**
- Name
- IP address
- Client ID (unique per tenant)
- Status: `up | down | unknown`

### Device (asset)
A device belongs to a gateway.

**Device fields**
- Name
- IP address (optional)
- Status: `up | down | unknown`

### Access Method
A method defines how to connect to a device.

Supported types:

- **SSH**
  - username
  - password *(raw, as currently configured)*
- **RDP**
  - port (default 3389)
  - username
  - password *(raw, as currently configured)*
- **WebApp**
  - path (e.g., `/`, `/admin`, `/dashboard`)

### Access Group
An access group is a “permission bundle” created by an admin.

An access group contains:
- **Members:** remote users who can use the group
- **Assets:** access methods that the group grants access to

### Session
A session is created whenever a user starts access to an asset via an access method.

Sessions power:
- **Active Sessions** page (running sessions)
- **Session History** page (ended/failed/terminated)

---

## Roles & permissions

### Admin
Admins can:
- Create/manage users (remote users)
- Register gateways and devices
- Create/manage access methods
- Create/manage access groups
- Add remote users to groups
- Add access methods (assets) to groups
- Block remote users
- View all sessions in the tenant
- Access all access groups by default (within the tenant)

### Remote user
Remote users can:
- Log in (if active)
- View access groups they belong to
- View assets allowed by those groups
- Create sessions only for allowed assets
- View their session history (based on UI policy)

---

## User status rules

Users can be:

- **Active**: can log in and create sessions.
- **Inactive**: account exists but should not access (no sessions).
- **Blocked**: cannot access; set by admin.

**Important**
- Only remote users are intended to be blocked.
- **Admin users cannot be blocked.**

---

## Admin guide

### 1) Log in (Admin)
1. Open the ConnectCopilot login page.
2. Enter admin credentials.
3. Select the correct tenant/workspace (if prompted).

---

### 2) Create a remote user
1. Go to **Users** → **Create User**
2. Enter:
   - Email
   - Display name (optional)
   - Role: **remote**
   - Status: **active** (recommended for onboarding)
   - Password
3. Save.

✅ The user can now log in, but they won’t see any assets until added to an access group.

---

### 3) Block a remote user
1. Go to **Users**
2. Select a remote user
3. Click **Block User**
4. Enter a reason (recommended)
5. Confirm.

**Effect**
- User status becomes **blocked**
- They cannot create new sessions (and typically cannot log in)

*(Optional policy: terminate the user’s active sessions when blocked. If you enable this later, blocked users will be disconnected immediately.)*

---

### 4) Add a gateway
1. Go to **Gateways** → **Add Gateway**
2. Fill:
   - Name
   - IP Address
   - Client ID
   - Status: up/down/unknown (or leave unknown)
3. Save.

---

### 5) Add devices under a gateway
1. Open a gateway → **Devices**
2. Click **Add Device**
3. Fill:
   - Device name
   - IP address (optional)
   - Status: up/down/unknown
4. Save.

---

### 6) Configure access methods on a device
1. Open a device → **Access Methods** → **Add Method**
2. Choose type and configure:

#### SSH
- Method name (example: `SSH Root`, `SSH AppUser`)
- Username
- Password

#### RDP
- Method name (example: `RDP Admin`)
- Port (default 3389)
- Username
- Password

#### WebApp
- Method name (example: `Web Console`)
- Path (example: `/`, `/admin`, `/dashboard`)

3. Save.
4. Ensure method status is **enabled** for it to be usable.

---

### 7) Create an access group (permission bundle)
1. Go to **Access Groups** → **Create Group**
2. Provide:
   - Group name (example: `Prod Support`, `DB Admins`)
   - Description (optional)
3. Save.

---

### 8) Add remote users to the access group
1. Open the access group → **Members**
2. Click **Add Member**
3. Select remote users
4. Save.

---

### 9) Add assets (access methods) to the access group
1. Open the access group → **Assets / Methods**
2. Click **Add Asset**
3. Select allowed access methods (SSH/RDP/WebApp)
4. Save.

✅ Members of this group can now connect to those assets.

---

## Remote user guide

### 1) Log in (Remote)
1. Open ConnectCopilot login page.
2. Enter credentials.
3. Select tenant/workspace (if prompted).

If you can’t log in, your account may be **inactive** or **blocked**.

---

### 2) View your available access groups and assets
After login you will see:
- Access groups you belong to
- Assets you can access (based on group mappings)

If you see nothing:
- You may not be added to any access group yet, or
- Your group is inactive, or
- No assets have been added to the group.

---

### 3) Start a session (connect)
1. Choose an **Access Group**
2. Select the target **Gateway → Device → Access Method**
3. Click **Connect / Start Session**

A session will be created and tracked as **active**.

---

### 4) End a session
- When you disconnect/close, the session becomes **ended** and moves to **Session History**.
- If admin terminates it, status becomes **terminated**.
- If connection fails, status becomes **failed**.

---

## Active sessions & session history

### Active Sessions
Shows sessions that are currently running.

Typical information displayed:
- User
- Access group
- Gateway/device
- Method type (SSH/RDP/WebApp)
- Start time
- Source IP (if captured)

Admin actions (if enabled):
- Terminate session

### Session History
Shows sessions that have ended or did not complete successfully.

Common filters:
- Date/time range
- User
- Gateway/device
- Status (ended/failed/terminated)
- Method type

---

## Troubleshooting

### I can’t see my device/asset
Admin should verify:
- You are in the correct tenant/workspace
- You are added to the access group (**Members**)
- The asset is added to that access group (**Assets/Methods**)
- Group is active
- Method is enabled

### Connection fails (SSH/RDP/WebApp)
Check:
- Gateway and device status
- IP address / port / path configuration
- Credentials configured for the access method
- Network reachability from gateway to device

### User cannot log in
Check user status:
- Active ✅
- Inactive ❌
- Blocked ❌

---

## Best practices

- Use clear naming:
  - Gateways: `region-env-gw-01` (e.g., `in-prod-gw-01`)
  - Devices: `db-prod-01`, `win-jump-02`
  - Methods: `SSH AppUser`, `RDP Admin`, `Web UI`
- Use least-privilege access:
  - Create groups per team/function and environment (Dev vs Prod)
  - Don’t put “all assets” into one group unless required
- Review session history periodically for audit and compliance

---

## Glossary

- **Tenant**: isolated workspace for an organization.
- **Gateway**: entry point containing devices/assets.
- **Device/Asset**: a managed target behind a gateway.
- **Access Method**: connection method (SSH/RDP/WebApp) + its configuration.
- **Access Group**: permission bundle of members + assets.
- **Session**: tracked connection event (active or historical).

"""