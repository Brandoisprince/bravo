# OMNILINK Automotive

Vehicles are treated as another kind of the owner's own connected device: read status, and —
only where the manufacturer officially allows it and the owner switches it on — a few comfort and
security commands. **BRAVO never drives, moves, steers, brakes or touches safety systems.** That
list of commands is closed in code (`bravo/automotive.py: COMMANDS`).

## What exists now (build 74, stages A–C)
| Piece | Status |
|---|---|
| Vehicle registry (name, brand, model, year; no VIN, no passwords) | built, tested |
| Standard adapter interface (unsupported = `NOT_SUPPORTED`) | built, tested |
| Simulated test car (labeled pretend everywhere) | built, tested |
| Telemetry with source, timestamp, staleness; unknown ≠ 0 | built, tested |
| Permissions per car (location + all controls OFF by default) | built, tested |
| Command router: permission → supported → confirm → de-dupe → send → verify → audit | built, tested |
| 🚗 Car tab on the phone | built |
| A real manufacturer adapter | **needs the owner's car + an authorized account** |
| OBD-II read-only diagnostics (Wi-Fi ELM327 adapter, ~$20) | built (build 91), tested on simulated replies; Bluetooth readers not yet |
| CarPlay app | needs a Mac, Xcode, a paid Apple Developer account and Apple's CarPlay entitlement |

## Ways to connect a real car (all official, owner's own account)
| Route | Notes |
|---|---|
| Brand's own owner API / app account | Tesla has a documented Fleet API that requires app registration [LIKELY]; most other brands offer no public owner API [LIKELY]. |
| Smartcar (aggregator) | One API across many brands, owner consents in a login screen; developer account required; free tier for a few cars [LIKELY]; exact brand/command coverage must be checked per car [GUESS]. |
| Home Assistant integration for the brand | Many brands have community integrations; quality varies; BRAVO already talks to Home Assistant (PC tab) [LIKELY]. |
| OBD-II port | Read-only engine codes, speed, RPM, coolant temp etc. on nearly every US car from 1996 on [VERIFIED: OBD-II mandated for US cars from model year 1996]. No remote control, only works plugged in. |

Not used: reverse-engineered/unofficial apps, scraping a manufacturer's website, sharing logins.

## What's needed from the owner
1. Make, model, year — picks the route above.
2. First priority: status? lock/unlock? climate? charging? diagnostics?
3. For a real connection: sign in once on the brand's or Smartcar's official consent page. The
   token goes to BRAVO's encrypted vault on the PC; it never goes into chat or the repo.
