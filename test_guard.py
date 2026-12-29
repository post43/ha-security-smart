import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent / "custom_components/security_smart"))
from guard import check, create, verify, valid

assert not valid('1234') and not valid('123abc')
stored=create('012345')
assert verify('012345',stored)
assert not verify('123456',stored)
assert not verify('012345',None)
assert check('away','disarmed',11,['off']) is None
assert check('night','disarmed',11,[])=='state'
for value in ['on','unavailable','unknown',None]:
    assert check('home','disarmed',11,[value])=='blocked'
assert check('disarm','triggered',11,['on']) is None
assert check('disarm','unavailable',11,[])=='unavailable'
assert check('away','pending',11,[])=='state'
