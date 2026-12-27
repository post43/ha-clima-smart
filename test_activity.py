import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'custom_components/clima_smart'))
from activity import Activity
from learning import Thermal

class TestActivity(unittest.TestCase):
    def setUp(self):
        self.model=Thermal()
        self.a=Activity()
        self.row=dict(current="auto",split="climate.a",temperature=19,split_target=21,group="D1")
    def check(self,code,stamp=0,peers=(),**kwargs):
        row={**self.row,**kwargs}
        result=self.a.evaluate(stamp,row,[row,*peers],self.model)
        self.assertEqual(result["activity"],code,result)
        return result
    def test_device(self):
        self.assertEqual(self.check("idle",hvac_action="idle")["activity_source"],"device")
        self.check("off",current="off",hvac_action="heating")
        self.check("unknown",current="unavailable")
        self.check("cooling",hvac_action="cooling")
    def test_thresholds(self):
        self.check("heating")
        self.check("cooling",temperature=23)
        self.check("idle",temperature=22,current="heat")
        self.check("reached",temperature=21.3)
        self.check("fan",current="fan_only")
        self.check("drying",current="dry")
        self.check("unknown",temperature=None)
        self.check("unknown",split_target=None)
    def test_meters(self):
        self.check("idle",compressor="off",split_power=900,activity_watts=100)
        self.check("idle",split_power=16,activity_watts=100)
        self.check("heating",temperature=20.6,split_power=150,activity_watts=100)
        self.check("idle",temperature=20.4,power=5000)
        self.check("heating",temperature=20.4,fan_mode="High")
    def test_dual(self):
        peer=dict(group="D1",split="climate.b",current="cool")
        self.check("idle",peers=[peer])
        self.check("heating",peers=[dict(peer,group="D2")])
        self.check("heating",peers=[dict(peer,current="off")])
    def test_trend(self):
        for i in range(17):
            self.check("idle" if i<16 else "holding",stamp=i*15,temperature=20.5)
        self.assertIsNone(self.check("idle",stamp=600,temperature=20.5)["trend_c_per_hour"])
        for i in range(1,17):
            r=self.a.evaluate(600+i*15,{**self.row,"temperature":20.5-i*.02},[],self.model)
        self.assertEqual(r["activity"],"idle")
        self.assertLess(r["trend_c_per_hour"],0)

if __name__=="__main__":
    unittest.main()
