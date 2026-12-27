import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'custom_components/clima_smart'))
from engine import owner,plan,shed
E="climate.ambulatorio"

class Test(unittest.TestCase):
    def test_priority(self):
        for mode in ("Manuale","ACH","Spenta","Automatica"):
            for period in ("Fuori fascia","Comfort"):
                self.assertEqual(owner(True,1,dict(ac_enabled=True,mode=mode,period=period),E),"VMC Smart")
    def test_release(self):
        p=dict(ac_enabled=False,clima_release=E)
        self.assertEqual(owner(True,1,p,E),"Clima Smart")
        for count,params in [(0,None),(1,None),(2,p),(1,dict(p,ac_error="Errore")),(1,dict(ac_enabled=False)),(1,dict(p,clima_release="climate.altro"))]:
            self.assertEqual(owner(True,count,params,E),"Attesa VMC")
        self.assertEqual(owner(False,0,None,E),"Clima Smart")
    def test_regulation(self):
        args=dict(mode="Automatica",current="off",temp=18,goal=21,season="heat",window="off",present="on",scheduled="on",blocked=False,power=False)
        for override,result in [({},"heat"),({"temp":21},None),({"season":"cool","temp":24},"cool"),({"window":"on"},"off"),({"blocked":True},None),({"scheduled":"off"},"off"),({"mode":"Manuale"},None),({"power":None},None),({"power":True},"off"),({"temp":None},None),({"present":"off"},"off")]:
            self.assertEqual(plan(**{**args,**override})[0],result)
    def test_energy(self):
        a=dict(meter="sensor.sede",power=6500,limit=6000,watts=1000,priority=1,owner="VMC Smart",current="heat",auto=False,split=E)
        b=dict(a,priority=5,owner="Clima Smart",auto=True,split="climate.ufficio")
        self.assertEqual(shed([a,b]),{b["split"]})
        self.assertEqual(shed([dict(a,power=7800),b]),{E,b["split"]})
if __name__=="__main__":
    unittest.main()
