"""Build 304: when the phone loses the PC, the top line said "offline — is bravo web running?" (a command name) and
nothing said WHY it fails away from home. Now plain words, a Tailscale-specific check when reached through
Tailscale, and the way to fix away-from-home on a home address (checked in Playwright with the PC unreachable)."""
from bravo import web as webmod


def test_plain_status_line():
    js = webmod.PAGE
    assert "is bravo web running" not in js and '"can\'t reach your PC"' in js


def test_away_hint_and_tailscale_check():
    js = webmod.PAGE
    assert "Away from home? This address only works on your home Wi-Fi." in js
    assert "💻 PC tab → 🌍 Away from home" in js and "🌍 Away from home" in js
    assert "the Tailscale app is ON on this phone" in js
