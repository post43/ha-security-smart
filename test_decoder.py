import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent / "custom_components/security_smart"))
import base64
from decoder import decode, zone, Changes

def encoded(msg):
    return base64.b64encode(msg.encode("utf-16-be")).decode()

assert zone(decode(encoded("Allarme di sistema: porta/finestra (07 Zona)"))) == "07"
assert decode(encoded("Sistema disattivato")) == "Sistema disattivato"
assert zone("Zona 1 e Zona 2") is None
assert decode("%%%") is None
tracker = Changes()
assert [tracker.observe(v) for v in ['a','a',None,'b','c','c']] == [False,False,False,False,True,False]
