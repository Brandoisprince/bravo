# BRAVO private infrastructure: security and multi-computer architecture

Core rule: every machine belongs to the owner. Every GPU workload must be authorized. Every
dataset must have controlled access. Every important file must be recoverable.

This document maps the owner's infrastructure spec onto what BRAVO does **today**, what the
owner sets in **Windows / the router**, and what comes **later**. It is honest about gaps: a
firewall or a VPN alone does not make a system secure.

## 0. Status at a glance (build 36)

| Area | Today | Gap / next |
|---|---|---|
| GPU ownership | Security watch lists every GPU program, who started it, its memory; flags unknown ones and crypto-miners | Automatic blocking needs admin rights: BRAVO reports, the owner decides |
| Open network doors | Flags SSH, RDP, VNC, WinRM, Docker, Jupyter and Ollama reachable from the network | — |
| Firewall / antivirus / disk encryption | Checked every 30 min (read-only) | BitLocker needs Windows Pro (Home has "Device encryption" on some PCs) |
| Admin accounts | Remembers the list; any new admin is an alert | — |
| Alerts | Saved as alerts, shown in the morning brief and Security card | Phone push needs HTTPS (Tailscale, phase 2) |
| Multi-computer | Fleet: pair PCs with a code, see stats, run safe actions | Traffic is plain HTTP on the home Wi-Fi; one key per PC, no per-device revoke yet (phase 2) |
| Shared brain | Other PCs use the GPU PC's brain **through BRAVO's key check**; Ollama itself is never opened | — |
| AI permissions | Approval gates for shell, tools, outward actions; sandbox; workspace confinement; audit log | BRAVO runs as the owner's Windows user, not a separate restricted account (phase 3) |
| Encryption & backups | Vault (build 38): encrypted private files, memory DB, API keys; encrypted, post-quantum backups; recovery drill ([crypto](BRAVO_CRYPTO_ARCHITECTURE.md)) | TPM-sealed keys; storage layout (phase 3) |
| Hardware inventory | One tap: all PCs, CPU, RAM, GPU, disks with health, drives, network | Router, NAS, phones: owner fills in |

## 1. GPU security

- No public GPU-sharing, no mining, no third-party workloads. BRAVO never offers its GPU to
  anyone outside the owner's fleet, and the fleet itself needs the owner's code.
- **Security watch** (PC tab) reads `nvidia-smi` compute processes, maps each PID to its
  Windows user, and judges: brain only = OK; unknown program = look at this; miner-like name
  (xmrig, nbminer, t-rex, lolminer…) = fix this.
- The Ollama engine listens only on `127.0.0.1`. If `OLLAMA_HOST=0.0.0.0` is ever set, or port
  11434 is reachable from the network, that is flagged as a problem: Ollama has no password.
- Models are only downloaded when the owner taps Set up / picks a model; never automatically
  from unknown sources.
- Not possible without admin rights: stopping another user's GPU process, per-app GPU access
  control. Windows Settings → System → Display → Graphics lets the owner set per-app GPU preference.

## 2. Private multi-computer network

```
                 Internet
                    │
              ┌─────┴─────┐
              │  Router    │  no port forwarding, WPS off, admin password changed,
              │ (firewall) │  firmware updated, guest Wi-Fi for visitors/smart devices
              └─────┬─────┘
       ┌────────────┼──────────────────────┐
  Main Wi-Fi / LAN (owner devices)     Guest Wi-Fi (TVs, smart plugs, visitors)
       │                                    ✗ no access to the main network
   ┌───┴────────────┬──────────────┐
 GPU PC (Dell)    Laptop(s)      iPhone
 BRAVO hub        BRAVO node     phone app
 Ollama 127.0.0.1 borrows brain  ──── talks only to BRAVO (key required)
       │  ▲
       └──┘  fleet + shared brain: BRAVO ↔ BRAVO with the PC's key (plain HTTP today)

 Phase 2: Tailscale mesh (encrypted, device identity, MFA via the owner's login,
          revoke a device in one click, works away from home, real HTTPS for the phone)
```

Segmentation, honestly: a normal home router gives two zones (main + guest). Separate zones for
AI servers / storage / admin need a router with VLANs (later, only if needed). Until then:
guest Wi-Fi for anything untrusted, and Tailscale ACLs to limit which device may reach which.

## 3. Storage (later: after the inventory)

Folder layout (on the biggest disk or a future NAS):
`/AI_MODELS /AI_DATASETS /PERSONAL_FILES /PROJECTS /MUSIC_AND_MEDIA /BACKUPS /ARCHIVES /SHARED_WORKSPACE`

- BRAVO gets read access only to folders the owner lists, write access only to
  `/SHARED_WORKSPACE` and its own `data/workspace`. Never `/PERSONAL_FILES` or `/BACKUPS`.
- RAID is not a backup. 3-2-1: three copies, two kinds of media, one offline or off-site.
  Test a restore every few months.
- Disk health: the inventory shows Windows' health status for each physical disk.
- No hardware purchase until the inventory shows what's missing.

## 4. Hardening checklist (prioritized)

1. Windows Update and NVIDIA driver up to date.
2. Firewall on for every profile (BRAVO checks).
3. Defender real-time protection on (BRAVO checks).
4. Disk encryption on, recovery key saved in the Microsoft account **and** on paper (BRAVO checks).
5. Password manager, unique passwords, MFA on Microsoft, Google, Apple, GitHub, Ollama, Anthropic.
6. Router: new admin password, WPS off, no port forwarding, firmware updated, guest Wi-Fi on.
7. Remote Desktop off unless used (BRAVO flags it); never expose SSH/RDP/NAS admin to the internet.
8. Only one admin account you use on purpose; daily work in a standard account when practical.
9. Secure Boot on (check: Start → System Information → Secure Boot State).
10. Install software only from the publisher or the Microsoft Store.

## 5. What the AI may and may not do

May: read memory and its workspace, run the approved local brain, use the GPU through Ollama,
search the web, write files inside its workspace, coordinate fleet PCs the owner paired, run
the owner-tapped PC actions.

Must not (enforced or by design): run shell commands without approval each time; install
tools without approval; touch firewall, accounts or security settings (BRAVO has no tool for
it; the security watch is read-only); open ports (only its own web port at start); install
remote-access software; share the GPU outside the fleet; upload private files (the About-me
document stays on the PC unless a cloud brain is chosen, which the Mind tab says); delete
data (deleting needs a confirm tap; Recycle Bin and temp clean are owner-tapped only).

Phase 3: run BRAVO under a separate standard Windows account with folder permissions, so a
mistake or a bad web page can't reach the owner's files at all.

## 6. Monitoring

Today: PC tab (CPU, RAM, disk, GPU, battery, biggest programs), Fleet (online/offline + stats
for every PC), Security watch, morning brief, audit log, Health check.
Later: failed logins (Windows Security log needs admin), backup status, disk SMART details,
per-PC network traffic.

## 7. Phased roadmap

| Phase | What | Risk | Rollback |
|---|---|---|---|
| 1 (now) | Inventory every PC; run Security watch on each; fix what it flags; router checklist | Low: read-only | n/a |
| 2 | Tailscale on every PC and the iPhone; BRAVO over Tailscale only; HTTPS + phone push; per-device fleet keys with revoke | Medium: can lock out remote access if misconfigured | Uninstall Tailscale; home Wi-Fi access still works |
| 3 | Restricted Windows account for BRAVO; storage layout; folder permissions | Medium | Run BRAVO as the owner again |
| 4 | Backups (3-2-1) with tested restore; NAS only if the inventory says it's needed | Low | — |
| 5 | VLANs / more GPUs / storage server, only when needed | Higher | Documented per change |

Before every consequential change: what it does, what could go wrong, what it affects, how to
undo it, and the owner's yes.

## 8. Interview: what the computers can't tell BRAVO

The hardware inventory (PC tab → 📋 Hardware inventory) answers most questions automatically.
The owner fills in the rest:

1. How many computers, which ones run Windows / Mac, and which are always on?
2. Router brand/model, and who set it up (internet provider box or own)?
3. Any external drives, NAS, or cloud storage (OneDrive, iCloud, Google Drive) in use? Roughly how many TB?
4. What is backed up today, and where?
5. Does anyone else use these computers or this Wi-Fi?
6. Need to reach BRAVO away from home?
7. Windows Home or Pro on each PC? (Settings → System → About)
