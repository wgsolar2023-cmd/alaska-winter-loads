"""Construct energy-conserving quarter hours. Independently check against hourly and 24/48/72 h summaries."""
import pandas as pd,numpy as np
from pathlib import Path
from glob import glob
import json
O=Path('Output')
q=pd.read_csv(O/'meter_intervals.csv.gz')
for c in ['start','end']:q[c]=pd.to_datetime(q[c],utc=True).dt.as_unit('ns').array.asi8//10**9
h=pd.read_csv(O/'winter_hourly.csv');t=pd.read_csv(O/'windows.csv')
allq=[];rows=[]
for (s,y),u in h.groupby(['station','winter']):
 first=int(pd.Timestamp(str(y)+'-12-01 09:00',tz='UTC').timestamp())
 edges=first+np.arange(8641)*900
 b=q[(q.station==s)&q.usable&(q.start<edges[-1])&(q.end>first)]
 lo=b.start.to_numpy();hi=b.end.to_numpy()
 assert (hi[:-1]<=lo[1:]).all() and (hi-lo<=1830).all()
 def integral(w):
  j=np.searchsorted(hi,edges,side='right');k=np.minimum(len(hi)-1,j)
  return np.r_[0,np.cumsum((hi-lo)*w)][j]+np.maximum(0,np.minimum(hi[k],edges)-lo[k])*w[k]
 coverage=np.diff(integral(np.ones(len(b))))
 energy=np.diff(integral(b.kW.values))/3600
 energy[coverage!=900]=np.nan
 assert np.allclose(energy.reshape(-1,4).sum(1),u.kWh,equal_nan=True,atol=2e-6)
 allq.append(pd.DataFrame(dict(station=s,winter=y,AKST=pd.date_range(f'{y}-12-01',periods=8640,freq='15min'),valid_s=coverage.astype(int),mean_kW=energy*4,kWh=energy)))
 for n in [24,48,72]:
  z=pd.Series(energy).rolling(n*4).sum().to_numpy()[n*4-1::4]
  v=t[(t.station==s)&(t.winter==y)&(t.hours==n)&(t.cap_seconds==1830)].iloc[0]
  assert np.isfinite(z).sum()==v.n
  if v.n>0:
   assert np.isclose(np.nanmedian(z),v.median_kWh,atol=2e-5)
   assert np.isclose(np.nanquantile(z,.95),v.p95_kWh,atol=2e-5)
  if n==24: rows.append([s,y,int(np.isfinite(energy).sum()),int(v.n),v.complete_hour_pct,v.median_kWh,v.p95_kWh])
pd.concat(allq).to_csv(O/'winter_15min.csv.gz',index=False,float_format='%.7f',compression={'method':'gzip','mtime':0})
pd.DataFrame(rows,columns='station winter complete_quarters complete_24h complete_hour_pct median_kWh_24 p95_kWh_24'.split()).to_csv(O/'review.csv',index=False,float_format='%.3f')
print('All interval checks passed')
