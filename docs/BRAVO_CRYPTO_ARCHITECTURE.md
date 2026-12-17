# BRAVO cryptographic architecture and threat model

Status: implemented in build 38 (`bravo/vault.py`), off until the owner turns it on
(PC tab → 🔐 Encryption). Rules followed: no invented algorithms; only libsodium (PyNaCl),
pyca/cryptography and SQLCipher; keys kept apart from the data they protect; nothing
encrypted until the keys have proven they unlock; a backup is made first.

## 1. What the actual machines are

Known: Windows laptops/desktops (main: Dell, Intel Core i7, NVIDIA RTX), Python 3.12, an
iPhone, a home Wi-Fi shared with other people, one PC also used by someone else, about 3 TB of storage.
Unknown yet (the Security watch and inventory report these): Windows Home vs Pro, TPM version,
BitLocker / Device-encryption state, Secure Boot. PCs with Windows 11 have TPM 2.0.

## 2. Recommendation, strongest practical first

1. **Full-disk encryption** (BitLocker on Pro: TPM + startup PIN; on Home: "Device
   encryption" where offered). This is the single biggest protection for a lost or stolen laptop.
   BRAVO checks it and never changes it (security settings are the owner's call). Save the
   recovery key in the Microsoft account **and** on paper.
2. **BRAVO vault on** for private data (below), with the recovery code on paper.
3. **Tailscale** for every device: end-to-end encrypted transport (WireGuard) between the
   phone and the PCs, which also lets BRAVO refuse to send recovery codes over plain Wi-Fi.
4. **Encrypted backups** copied off the PC (USB drive kept elsewhere), with a recovery drill
   every few months.

## 3. Key hierarchy

```
 Recovery code (paper, ~118 bits)          Windows login (DPAPI)
        │ Argon2id (3 passes, 256 MiB)            │
        ▼                                          ▼
 Recovery KEK ──AES-256-GCM──► ROOT ◄── device slot: DEK wrapped by DPAPI
                               │   (DEK + X25519 secret + ML-KEM-768 seed)
                               ▼
                    DEK (256-bit random)
          HKDF-SHA256 │ "files" │ "app secrets" │ "sqlcipher"
                      ▼         ▼               ▼
        XChaCha20-Poly1305   AES-256-GCM     SQLCipher 4 (AES-256-CBC + HMAC-SHA512 per page)
        About me, fleet.json, API keys,      memory database
        persona backups      brain key

 Backup: fresh random key BK ─ libsodium secretstream (XChaCha20-Poly1305, 1 MiB chunks, FINAL tag)
         BK wrapped (AES-256-GCM) under HKDF(X25519 secret ‖ ML-KEM-768 secret, bound to all public values)
         The backup header carries the recovery slot, so a new PC needs only the file + the code.
```

- Keyring: `%LOCALAPPDATA%\BRAVO-keys\keyring.json`, **outside** BRAVO's data folder, so it
  is never inside a backup of the data, never reachable by agent file tools (they're confined
  to `data/workspace/`), never in a prompt, log or memory row. The DEK only exists in BRAVO's
  process memory while it runs. The recovery code is never stored anywhere.
- Every ciphertext carries a 4-byte key ID and an authenticated header; file ciphertexts are
  bound to their file name (a swapped or edited file fails to decrypt).

## 4. The ten items

| # | Item | Status |
|---|---|---|
| 1 | AES-256-GCM | Used for app secrets and key wrapping (12-byte random nonces; few messages per key, well within limits). |
| 2 | XChaCha20-Poly1305 | Used for files and (as secretstream) backups: 192-bit random nonces, no nonce-reuse risk. |
| 3 | Argon2id | libsodium argon2id13, 3 passes, 256 MiB (~0.5 s). The code is random, not a password, so this is defense in depth; stronger settings would cost seconds per unlock for no real gain. |
| 4 | Hardware-backed keys | Windows DPAPI today: protected by the owner's Windows login. **Not TPM-sealed.** TPM sealing (CNG Platform Crypto Provider) is the next step; it is not shipped yet because untested key-storage code risks locking the owner out. Full-disk encryption with TPM covers the disk underneath. |
| 5 | Full-disk encryption | Windows BitLocker / Device encryption. Checked by the Security watch, recommended above, never toggled by BRAVO. |
| 6 | Encrypted memory and knowledge | SQLCipher database with full-text search intact, converted on the next start after the vault is turned on (it must be closed to convert safely). |
| 7 | End-to-end encrypted communication | Tailscale (WireGuard: Curve25519, ChaCha20-Poly1305) between owner devices; `tailscale serve` gives HTTPS inside the tailnet. No custom protocol. Plain home Wi-Fi traffic is not end-to-end encrypted: avoid it for sensitive use. |
| 8 | Independent backups | Separate random key per backup, hybrid KEM, recovery slot inside: restorable on any PC with the code, independent of this PC's DPAPI or disk. |
| 9 | Rotation and recovery | "Change all keys": backup first, new DEK and new code, files re-encrypted at once, database re-keyed at next start. Recovery drill decrypts the newest backup in memory and records the date. `bravo restore <file>` rebuilds keys on a new PC; the existing data folder is moved aside, never deleted. |
| 10 | Post-quantum (ML-KEM) | **Implemented for backups**: hybrid X25519 + ML-KEM-768 (FIPS 203, via pyca/cryptography). A backup stays protected unless both are broken. Symmetric parts (AES-256, XChaCha20) are already quantum-resistant at 256-bit keys. TLS hybrids (X25519MLKEM768) appear automatically where the browser and server both support them. |

## 5. Threat model

| Threat | Protected? |
|---|---|
| Laptop lost or stolen, powered off | Yes with full-disk encryption; private BRAVO data and keys stay encrypted even without it, but the keyring is only as strong as the Windows password |
| Someone copies BRAVO's data folder | Yes: private files, database and secrets are ciphertext, and the keys aren't in that folder |
| Backup file leaked (USB, cloud) | Yes: needs the recovery code; post-quantum hybrid |
| Backup tampered or truncated | Detected (AEAD and secretstream FINAL tag) |
| Another person on the home Wi-Fi | Recovery codes never travel over plain Wi-Fi. The page key does, until Tailscale is used: use Tailscale |
| Another person on the shared PC | Give that PC only a brain-only key. Their Windows account can't unwrap the owner's DPAPI keys |
| Malware running as the owner's Windows user | **Not protected**: it can ask DPAPI just like BRAVO can. Defender, updates and least privilege are the defense here |
| A cloud brain (Claude / Ollama Cloud) | Sees what's sent to it, including the About-me text when chosen. The local brain keeps everything on the PC |
| Recovery code lost and PC dies | **Data is gone.** That's the price of real encryption: no backdoor exists, by design |
| Quantum computer in the future | Backups: hybrid ML-KEM. At-rest symmetric data: 256-bit keys hold |

## 6. Procedures

**Turn on:** PC tab → 🔐 Encryption, on the PC itself or over Tailscale. BRAVO self-tests the
keys, makes an encrypted backup, proves the code opens it, then encrypts files and secrets, shows
the code once, asks the owner to type it back, and restarts to encrypt the database.

**Every few months:** Back up now → copy the newest `.bravo` file to a USB drive kept away
from the PC → Recovery drill.

**New or repaired PC:** install BRAVO, copy the backup file over, open a command window in
the BRAVO folder and run `.venv\Scripts\bravo restore <file>`, then type the code.

**Suspected leak of the code:** Change all keys, write the new code down, make a new backup,
then destroy old backups and the old code.
