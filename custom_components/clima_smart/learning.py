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
        weekday=f"{season}_day{now.weekday()}_{now.hour//2}"
        if value is not None:
            today=now.date().isoformat()
            for bucket in (weekday,slot):
                samples=[pair for pair in choices.get(bucket,[]) if pair[0]!=today]
                choices[bucket]=(samples+[[today,value]])[-7:]
            self.dirty=True
        for bucket in (weekday,slot):
            samples=[v for date,v in choices.get(bucket,[]) if 0<=(now.date()-datetime.fromisoformat(date).date()).days<=56]
            if len(samples)>=3 and samples.count(median(samples))>=max(3,len(samples)//2+1):
                return int(median(samples))
        return None

    def passive(self,stamp,temp,outside,valid):
        """Estimate fractional temperature drift per hour, not heat loss in watts."""
        if (not valid or temp is None or outside is None or not -5<temp<50
                or not -50<outside<60 or abs(temp-outside)<4):
            self.idle=None
            return
        prev=getattr(self,"idle",None)
        if not prev or not 0<=stamp-prev[3]<=90 or abs(outside-prev[2])>2:
            self.idle=(stamp,temp,outside,stamp)
            return
        start,initial,ambient,_=prev
        duration=(stamp-start)/3600
        self.idle=(start,initial,ambient,stamp)
        if duration<0.5:
            return
        if abs(temp-initial)<0.2 and duration<1.5:
            return
        rate=(initial-temp)/((initial-ambient)*duration)
        if 0<=rate<=0.35:
            values=self.data.setdefault("drift",[])
            self.data["drift"]=(values+[round(rate,5)])[-24:]
            self.dirty=True
        self.idle=(stamp,temp,outside,stamp)

    def weather_adjust(self,eta,season,current,forecast):
        samples=self.data.get("drift",[])
        if eta is None or eta<=0 or len(samples)<3 or current is None or forecast is None:
            return eta
        change=(current-forecast)*(1 if season=="heat" else -1)
        adjustment=median(samples)*change/(60*median(self.data[season]))
        return ceil(eta*(1+max(-.2,min(.2,adjustment))))
