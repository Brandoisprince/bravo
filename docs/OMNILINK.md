# OMNILINK — BRAVO's personal device layer

Status, architecture and plan for connecting BRAVO to the owner's own devices.
Built inside the existing BRAVO app (no second app), on the Windows 11 PC as hub and the
iPhone (BRAVO's phone page) as the command screen.

## Ground rules (enforced in code, not just written here)

| Rule | Where it's enforced |
|---|---|
| Seeing a device is not permission to control it | `devices.py` is look-only; control needs an owner-added entry (`smarthome.py`) or a per-entity grant (`homeassistant.py`) |
| Home network only | `smarthome.is_home_address`, `homeassistant.check_url` — public IPs/domains refused, re-checked at send time |
| Documented interfaces only | Roku ECP, Wake-on-LAN magic packet, Home Assistant REST API |
| Secrets never in plain files | HA token stored only via the encrypted vault (`BRAVO_HA_TOKEN`); connecting is refused if the vault is off |
| Default read-only | every Home Assistant entity starts "view only"; owner grants "control" per entity; revocable |
| Physically consequential = ask every time | locks and covers (garage doors) need a confirm on each command |
| Never claim unverified success | HA commands read the state back; "sent, but it still reads off" when it didn't change |
| Every attempt attributable | audit events `smart.*`, `ha.connect`, `ha.perm`, `ha.do` (including refused attempts) |
| No runaway loops | rate limit: 10 Home Assistant commands per 10 seconds |

## Architecture today

```
 iPhone (BRAVO page, authenticated key)
        │
 Windows 11 PC — BRAVO web server (bravo/web.py)
        ├── devices.py        Level 1: passive neighbor/ARP list ("What's on my Wi-Fi?")
        ├── smarthome.py      owner-added registry: Roku TV remote (ECP :8060), Wake-on-LAN
        ├── homeassistant.py  bridge to Home Assistant (thousands of brands via one API)
        └── store.py / vault  settings + audit log; encrypted secrets
                 │
 Home Assistant (recommended: Home Assistant OS in a VM on the same PC, or a small box)
        └── lights, plugs, speakers, locks, covers, Matter devices …
```

## Adapter status vs. the OMNILINK interface

| Interface | Roku | Wake-on-LAN | Home Assistant |
|---|---|---|---|
| discover / identify | via Wi-Fi list + `roku_info` | via Wi-Fi list (MAC) | `states()` inventory |
| authenticate / pair | none needed (Roku design, LAN only) | none (standard) | long-lived token, verified by ping before saving |
| get_status | `roku_info` power mode | — | per-entity state |
| execute_authorized_action | owner tap | owner tap | permission + confirm + verify |
| disconnect / revoke | remove device | remove device | disconnect clears token, address and all grants |

## Setting up Home Assistant on the PC (owner steps, not automated)

1. Install a VM app (VirtualBox is free) and the official Home Assistant OS VM image from
   home-assistant.io (Installation → Windows). Give it 2 CPU cores and 4 GB of memory.
2. Open `http://homeassistant.local:8123`, create the account, add your devices (it finds many
   automatically).
3. Profile (bottom-left) → Security → Long-lived access tokens → Create token.
4. BRAVO phone page → PC tab → 🔐 vault on → 🏠 Home Assistant → paste address + token → Connect.
5. Tick "BRAVO may control" only on the devices you want BRAVO to operate.

Away from home: use BRAVO's existing authenticated remote access (Tailscale) — never open router ports.

## Not verified yet

Nothing in OMNILINK has been run against real hardware from the build machine (Linux, no devices).
Tests use simulated devices and an in-memory Home Assistant. The owner's first real connection is
the first live test.

## Next steps

1. Natural-language router: "BRAVO, turn off the kitchen light" → same permission + confirm + verify path.
2. Device events: notice when a device goes offline/online and say so in the morning brief.
3. Philips Hue direct adapter (pairing by pressing the bridge button) for people without Home Assistant.
4. mDNS/SSDP discovery so the Wi-Fi list can name TVs, speakers and printers by what they advertise.
