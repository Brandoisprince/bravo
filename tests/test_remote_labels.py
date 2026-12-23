"""Build 220: the phone remote's volume/play/mute buttons say what they do (icons alone were easy to mix up),
and the 🗑️ remove button is thumb-sized (it was 41×33, right under the TV's name). Remove still asks first."""
from bravo import web as webmod


def test_labels():
    p = webmod.PAGE
    for want in ('["volume_down","🔉 Vol −"]', '["volume_up","🔊 Vol +"]', '["mute","🔇 Mute"]', '["play","⏯ Play"]'):
        assert want in p
    assert 'volume_up:"🔊 Vol +",volume_down:"🔉 Vol −"' in p


def test_remove_button_size_and_confirm():
    p = webmod.PAGE
    assert 'del.style.cssText="padding:6px 10px;min-width:44px;min-height:44px"' in p
    assert 'if(!confirm("Remove "+d.name+" from My devices?"))return;' in p
