"""Local thermal observations. No sensor history leaves Home Assistant."""
from datetime import datetime
from math import ceil
from statistics import median

class Thermal:
    def __init__(self):
        self.data={"heat":[],"cool":[],"choices":{}}
        self.start=None
        self.last=None
        self.absent=None
        self.early=None
        self.dirty=False

    def observe(self, stamp, temp, season, running):
        if not running or temp is None or not -5<temp<50:
            self.start=self.last=None
            return
        if (self.start is None or self.start[2]!=season or
            not 0<=stamp-self.last<=90):
            self.start=(stamp,temp,season)
        self.last=stamp
        t,initial,_=self.start
        elapsed=(stamp-t)/60
        gain=(temp-initial)*(1 if season=="heat" else -1)
        if gain<-.3 or elapsed>40:
            self.start=(stamp,temp,season)
        elif elapsed>=10 and gain>=.35:
            rate=gain/elapsed
            if .01<=rate<=.25:
                self.data[season]=(self.data[season]+[round(rate,5)])[-18:]
                self.dirty=True
            self.start=(stamp,temp,season)

    def estimate(self,temp,goal,season):
        rates=self.data[season]
        if temp is None or len(rates)<3:
            return None
        delta=(goal-temp)*(1 if season=="heat" else -1)
        return max(0,ceil(delta/median(rates)))

    def anticipate(self,now,event,eta,limit,valid):
        if isinstance(event,str):
            try:
                event=datetime.fromisoformat(event)
            except ValueError:
                event=None
        if not valid or not limit or not isinstance(event,datetime) or event.tzinfo is None:
            self.early=None
            return False,None
        left=ceil((event.timestamp()-now.timestamp())/60)
        if self.early!=event.timestamp() or not 0<left<=limit:
            self.early=None
        if eta is not None and eta>0 and 0<left<=min(limit,eta):
            self.early=event.timestamp()
        return self.early is not None,left if left>0 else None

    def away(self,stamp,enabled,minutes):
        if not enabled or not minutes:
            self.absent=None
            return False
        if self.absent is None:
            self.absent=stamp
        return stamp-self.absent>=minutes*60

    def choice(self,now,season,value=None):
        slot=f"{season}_{int(now.weekday()>=5)}_{now.hour//2}"
        choices=self.data["choices"]
        if value is not None:
            today=now.date().isoformat()
            samples=[pair for pair in choices.get(slot,[]) if pair[0]!=today]
            choices[slot]=(samples+[[today,value]])[-7:]
            self.dirty=True
        samples=[v for date,v in choices.get(slot,[]) if 0<=(now.date()-datetime.fromisoformat(date).date()).days<=56]
        if len(samples)>=3 and samples.count(median(samples))>=max(3,len(samples)//2+1):
            return int(median(samples))
        return None
