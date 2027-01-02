import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent / "custom_components/security_smart"))
from journal import Journal
log=Journal([])
assert not log.transition(None,'triggered',0)
assert not log.transition('unavailable','triggered',1)
log.message('01','Test',2,False)
log.transition('armed_home','triggered',3)
assert 'zone' not in log.rows[0]
log.message('02','Altro',10,True)
assert log.rows[1]['zone']=='02'
log.message('03',None,19,True)
assert log.rows[2]['ambiguous'] and 'zone' not in log.rows[2]
log.transition('armed_away','triggered',30)
log.message('01','Test',56,True)
assert 'zone' not in log.rows[1]
log.transition('armed_away','triggered',60)
new=Journal(log.rows)
new.message('04',None,61,True)
assert 'zone' not in new.rows[1]
for n in range(250):
    new.append('fire',str(n))
assert len(new.rows)==200 and new.rows[0]['value']=='249'

j=Journal([])
assert not j.passive("disarmed",{"sub_state":0},0)
assert j.transition("disarmed","armed_home",2)
assert j.message("02","Studio",11,False,"armed_home")
assert j.rows[0]["since_arm"]==9 and j.rows[0]["mode"]=="armed_home"
assert j.passive("armed_home",{"sub_state":"1","master_state":"normal"},12)
assert j.rows[0]["dp"]==39 and "zone" not in j.rows[0]
assert not j.passive("armed_home",{"sub_state":"1","master_state":"normal"},15)
assert j.passive("armed_home",{"sub_state":"1","master_state":"alarm"},65)
assert "since_arm" not in j.rows[0] and j.rows[0]["dp"]==32
assert not j.passive("unavailable",{},67)
assert not j.passive("armed_home",{"sub_state":"0"},68)
assert j.transition("armed_home","disarmed",69)
j.message("02","Studio",70,False,"disarmed")
assert "since_arm" not in j.rows[0]
