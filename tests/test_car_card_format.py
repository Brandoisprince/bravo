"""Build 221: Car tab readings read like chat — "11,330 mi", "78%", "70°F" — and Remove is thumb-sized."""
from bravo import web as webmod


def test_format():
    p = webmod.PAGE
    assert 'if(typeof v=="number")return v.toLocaleString("en-US");' in p
    assert '(CARLBL[k][1]=="%"||CARLBL[k][1]=="°F"?"":" ")+CARLBL[k][1]' in p


def test_remove_car_button():
    p = webmod.PAGE
    assert 'rm.style.cssText="margin-top:8px;min-height:44px;padding:10px 14px"' in p
    assert 'if(!confirm("Remove "+v.name+" and its permissions?"))return;' in p
