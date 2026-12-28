import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'custom_components/clima_smart'))
from learning import Thermal
from twin import Twin,predict

class TestTwin(unittest.TestCase):
    def setUp(self):
        self.model=Thermal()
        self.t=Twin()
        self.r=dict(temperature=20.,outdoor=None,current="off",owner="Clima Smart",
                    window_state="off",compressor=None,forecast=None,auto=True,profile="Automatica",
                    goal=21,season="heat",virtual=False,occupied="on")
    def run_sample(self,i,**kw):
        return self.t.update(self.model,{**self.r,**kw},i*60,21)
    def test_learning(self):
        for i in range(181):
            out=self.run_sample(i,temperature=22-i/120)
            if i<90: self.assertIsNone(out["off30"])
        self.assertEqual(out["checks"],3)
        self.assertEqual(out["mae"],0)
        self.assertEqual(out["off60"],20)
        self.assertTrue(out["adjacent"])
        self.assertIsNone(self.run_sample(182,window_state="on")["off30"])
        for i in range(184,250):
            self.run_sample(i,temperature=20.5)
        self.assertEqual(len(self.model.data["twin"]["idle"]),8)
    def test_cutoff(self):
        for i in range(181):
            self.run_sample(i,current="heat" if i%20==0 else "off")
        self.assertFalse(self.model.data["twin"]["idle"])
        self.assertIsNone(self.run_sample(200,temperature=None)["off30"])
    def test_energy(self):
        for i in range(48):
            out=self.run_sample(i,current="heat",temperature=18+i/30,split_power=1000)
        self.assertAlmostEqual(out["heat_per_kwh"],2)
        self.assertIsNone(out["cool_per_kwh"])
        self.assertIsNone(self.run_sample(48,split_meter="sensor.changed")["heat_per_kwh"])
    def test_schedule(self):
        self.model.data.update(drift=[.1]*3,heat=[.05]*3)
        data=self.run_sample(0,outdoor=10,lead_max=60,starts_in=60,ordinary_target=21)
        self.assertEqual(data["minutes"],20)
        self.assertTrue(0<data["start_at"]<2400)
        self.assertEqual(data["by"],3600)
        self.assertTrue(self.run_sample(1,outdoor=10,lead_max=5,starts_in=60,ordinary_target=21)["short_lead"])
        self.assertNotIn("start_at",self.run_sample(2,outdoor=10,lead_max=60,starts_in=60,owner="VMC Smart",vmc={}))
    def test_history(self):
        for i in range(1801):
            out=self.run_sample(i)
        self.assertEqual((out["idle_count"],out["checks"]),(48,24))
        self.assertIsNone(self.run_sample(1802,temperature=28)["off30"])
    def test_neighbors(self):
        samples=[[20,None,23,.4]]*9+[[20,None,16,-.3]]*9
        self.assertEqual(predict({"twin":{"idle":samples}},20,None,None,16)[0][0],19.7)

if __name__=="__main__":
    unittest.main()
