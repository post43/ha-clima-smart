import sys,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'custom_components/clima_smart'))
from learning import Thermal

class TestLearning(unittest.TestCase):
    def setUp(self):
        self.m=Thermal()
        self.now=datetime(2026,1,5,8,0,tzinfo=timezone.utc)

    def test_rates(self):
        for i in range(31):
            self.m.observe(i*60,18+i*.05,'heat',True)
            if i<30:
                self.assertIsNone(self.m.estimate(19,21,'heat'))
        self.assertEqual(self.m.estimate(19,21,'heat'),40)
        self.assertIsNone(self.m.estimate(27,24,'cool'))
        for i in range(31):
            self.m.observe(2000+i*60,28-i*.1,'cool',True)
        self.assertEqual(self.m.estimate(27,24,'cool'),30)
        self.assertEqual(self.m.estimate(23,24,'cool'),0)

    def test_bad_samples(self):
        for t in (0,720,1440,2160):
            self.m.observe(t,17+t/720,'heat',True)
        self.m.observe(2180,20,'heat',False)
        self.assertEqual(self.m.data['heat'],[])
        self.assertIsNone(self.m.start)

    def test_preheat(self):
        event=self.now+timedelta(minutes=30)
        self.assertFalse(self.m.anticipate(self.now,event,45,20,True)[0])
        self.assertFalse(self.m.anticipate(self.now,event,None,45,True)[0])
        self.assertTrue(self.m.anticipate(self.now,event.isoformat(),35,45,True)[0])
        self.assertTrue(self.m.anticipate(self.now,event,18,45,True)[0])
        self.assertFalse(self.m.anticipate(self.now,event,35,45,False)[0])
        self.assertFalse(self.m.anticipate(self.now,'bad',35,45,True)[0])

    def test_absence(self):
        self.assertFalse(self.m.away(0,True,20))
        self.assertTrue(self.m.away(1200,True,20))
        self.assertFalse(self.m.away(1250,False,20))
        self.assertFalse(self.m.away(1260,True,20))

    def test_preferences(self):
        for i in range(5):
            self.assertIsNone(self.m.choice(self.now,'heat',22))
        for i in (1,2):
            self.m.choice(self.now+timedelta(days=i),'heat',22)
        now=self.now+timedelta(days=3)
        self.assertEqual(self.m.choice(now,'heat'),22)
        self.assertIsNone(self.m.choice(now,'cool'))
        self.assertIsNone(self.m.choice(now+timedelta(hours=2),'heat'))
        self.assertIsNone(self.m.choice(now+timedelta(days=2),'heat'))
        self.assertIsNone(self.m.choice(now+timedelta(days=70),'heat'))
if __name__=="__main__":
    unittest.main()
