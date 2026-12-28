import sys
from datetime import datetime, timedelta
sys.path.insert(0,"custom_components/clima_smart")
from habits import routine, perceived
from learning import Thermal

assert "35,0" in perceived(28,60)
assert "non disponibile" in perceived(24,None)
assert "sotto" in perceived(18,70)
m=Thermal()
start=datetime(2026,11,2,9)
for w in range(3):
    day=start+timedelta(weeks=w)
    for minute in range(16):
        routine(m,day+timedelta(minutes=minute),"p","on")
    m.choice(day,"heat",22)
    for i in range(1,5):
        m.choice(day+timedelta(days=i),"heat",20)
now=start+timedelta(weeks=3)
assert m.choice(now,"heat")==22
assert m.choice(now,"cool")==None
assert "3/3" in routine(m,now-timedelta(hours=1),"p","off")
assert "disponibile" in routine(m,now,"p","unknown")
assert "3/3" not in routine(m,now,"new","off")
routine(m,now,None,None)
assert "presence_days" not in m.data
for minute in [0,20]:
    routine(m,now+timedelta(minutes=minute),"p","on")
assert not m.data["presence_days"]
