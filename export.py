import pandas as pd,numpy as np
from pathlib import Path
O=Path('Output')
r=pd.read_csv(O/'review.csv')
sel=r[r.complete_hour_pct>=95].copy()
s=pd.read_csv(O/'windows.csv')
g=pd.read_csv(O/'winter_15min.csv.gz')
q=pd.read_csv(O/'quality.csv')
h=pd.read_csv(O/'winter_hourly.csv')
cols=['station','winter']
for d in [24,48,72]:
 a=s.query('hours==@d and cap_seconds==1830')[cols+['n','median_kWh','p95_kWh','maximum_kWh']].copy()
 a.columns=cols+[x+'_'+str(d)+'h' for x in a.columns[2:]]
 sel=sel.merge(a,on=cols,validate='one_to_one')
sel=sel.drop(columns=['complete_24h','median_kWh_24','p95_kWh_24'])
sel.to_csv(O/'priority.csv',index=False,float_format='%.3f')
pub=g.merge(sel[cols],on=cols,validate='many_to_one')
pub.to_csv(O/'priority_quarter_hours.csv',index=False,float_format='%.6f')
p=pub.query('station=="Kwethluk_WTP"').copy()
assert p.mean_kW.count()==8564
p.to_csv(O/'Kwethluk_WTP_15min.csv',index=False,float_format='%.5f')
assert len(sel)==8 and len(pub)==8*8640
for row in sel.itertuples():
 a=q[(q.station==row.station)&(q.period==str(row.winter))].iloc[0]
 assert abs(a.energy_integrated_kWh-a.register_change_kWh)<1
print('complete quarters',pub.kWh.count(),'complete hours',h.merge(sel[cols]).kWh.count())
print(pd.read_csv(O/'school_info.csv').observed_hours.sum())
print(sel.to_string(index=False))
