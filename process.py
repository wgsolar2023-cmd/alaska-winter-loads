"""Offline meter and generation checks, V51. Python 3.12, numpy, pandas."""
from pathlib import Path
import numpy as np,pandas as pd,json,hashlib
D=Path('Input');O=Path('Output');O.mkdir(exist_ok=True)
m=pd.read_csv(D/'download.csv')
def load(f):
 p=Path(f);assert hashlib.sha256(p.read_bytes()).hexdigest()==m.loc[m.file==f,'sha256'].item()
 a=json.loads(p.read_text())['data'];assert a['reading_timezone']=='UTC'
 df=pd.DataFrame(a['readings'],columns=['utc','value']);assert len(df)==m.loc[m.file==f,'rows'].item()
 df.utc=pd.to_datetime(df.utc,utc=True)
 assert df.utc.is_monotonic_increasing and not df.utc.duplicated().any()
 return df
def write(x,n):
 x.to_csv(O/(n+'.csv'),index=False,float_format='%.7f')
ids={'072F04':'Togiak_WTP','072F4F':'Kwethluk_WTP','0AC908':'Kotlik_WTP','0AC97C':'Buckland_WTP','0B5537':'Eek_circulation','0B5538':'Eek_WTP','067700':'Brevig_meter','09C8D8':'Ambler_panel_A'}
met=[]; raw=[]
for l in m.itertuples():
 if l.sensor[10:16] in ids:continue
 a=load(l.file)
 if a.empty:continue
 met.append([l.site,l.label,l.units,l.period,len(a),a.value.min(),a.value.max(),(a.value==0).sum()])
 if l.site=='Kiana':raw.append(a.assign(channel=l.label,units=l.units))
write(pd.DataFrame(met,columns='site label units period rows min max zeros'.split()),'excluded')
write(pd.concat(raw),'Kiana_pumps_flagged')
p=pd.read_csv(D/'Kiana_PCE.csv'); p=p[p.peak_consumption_kw>0].copy()
assert (p.imputed_peak_consumption_kw==False).all() and (p.imputed_diesel_kwh_generated==False).all()
p['gross_mean_kW']=p.diesel_kwh_generated/(24*pd.to_datetime(p.date).dt.days_in_month)
p['peak_over_gross_mean']=p.peak_consumption_kw/p.gross_mean_kW
write(p,'Kiana_peaks')
jan=p.loc[p.date=='2026-01-01'].iloc[0]
h=pd.read_csv(D/'Kiana_2003_January.csv')
for c in ['shape','V48_shape']:h['scaled_'+c+'_kW']=h[c]/h[c].mean()*jan.gross_mean_kW
write(h,'Kiana_peak_check')
print('January 2026',jan.gross_mean_kW,jan.peak_consumption_kw,h.iloc[:,-2:].max().values)
parts=[];summary=[];allhours=[];weekly=[]
for key,site in ids.items():
 frames=[]
 for l in m[(m.sensor.str[10:16]==key)&(m.units=='Watts')].itertuples():
  w=load(l.file);a=load(l.file.replace('pulseAbs-','pulseAbs_raw-'))
  if min(len(w),len(a))<2:continue
  ta=a.utc.dt.as_unit('ns').array.asi8//10**9;tb=w.utc.dt.as_unit('ns').array.asi8//10**9
  mid=(ta[1:]+ta[:-1])/2
  j=np.searchsorted(tb,mid-2);good=abs(tb[j.clip(max=len(tb)-1)]-mid)<=2
  dt=np.diff(ta);dv=np.diff(a.value.values)
  powr=w.value.values[j.clip(max=len(tb)-1)]/1000
  e=powr*dt/3600
  # Exclude discontinuities, possible register resets or inconsistent readings.
  valid=good&(dv>=0)&(np.abs(e-dv)<=1.02)&(dt>0)&(powr>=0)
  z=pd.DataFrame(dict(start=ta[:-1],end=ta[1:],seconds=dt,kW=powr,kWh=e,delta_register=dv,valid=valid,period=l.period))
  summary.append([site,l.period,len(a),len(w),len(ta)-1,int(good.sum()),int(valid.sum()),int((dv<0).sum()),int((dt>1830).sum()),e[valid].sum(),dv[valid].sum()])
  frames.append(z)
 z=pd.concat(frames,ignore_index=True).drop_duplicates('start',keep='first').sort_values('start')
 assert (z.start.values[1:]>=z.end.values[:-1]).all()
 z=z[z.valid].copy()
 z['usable']=z.seconds<=1830
 z['station']=site
 parts.append(z)
 # Fixed AKST clock only for winter. No summer DST interpretation.
 for y in [2024,2025]:
  first=int(pd.Timestamp(str(y)+'-12-01 09:00',tz='UTC').timestamp())
  last=int(pd.Timestamp(str(y+1)+'-03-01 09:00',tz='UTC').timestamp())
  a=z[(z.start<last)&(z.end>first)].copy()
  if a.empty:continue
  for cap in [1830,930]:
   b=a[(a.seconds<=cap)].copy()
   lo=np.maximum(b.start.to_numpy(),first)-first;hi=np.minimum(b.end.to_numpy(),last)-first
   energy=np.zeros((last-first)//3600);cover=energy.copy()
   for offset in [0,1]:
    idx=lo//3600+offset
    dur=np.maximum(0,np.minimum(hi,(idx+1)*3600)-np.maximum(lo,idx*3600))
    keep=dur>0
    np.add.at(cover,idx[keep],dur[keep])
    np.add.at(energy,idx[keep],dur[keep]*b.kW.to_numpy()[keep]/3600)
   assert cover.max()<=3600 and cover.sum()==sum(hi-lo)
   assert abs(energy.sum()-((hi-lo)*b.kW.to_numpy()).sum()/3600)<1e-6
   complete=cover==3600
   energy[~complete]=np.nan
   if cap==1830:
    allhours.append(pd.DataFrame(dict(station=site,winter=y,AKST=pd.date_range(str(y)+'-12-01',periods=len(energy),freq='h'),valid_seconds=cover,kWh=energy)))
   for h in [1,24,48,72]:
    e=pd.Series(energy).rolling(h,min_periods=h).sum().dropna()
    weekly.append([site,y,cap,h,len(e),len(energy)-h+1,complete.mean()*100,e.median(),e.quantile(.95),e.max()])
write(pd.DataFrame(summary,columns='station period n_register n_power pairs aligned consistent negative_register over_1830s energy_integrated_kWh register_change_kWh'.split()),'quality')
q=pd.concat(parts,ignore_index=True)
for c in ['start','end']:q[c]=pd.to_datetime(q[c],unit='s',utc=True)
q.drop(columns=['valid']).to_csv(O/'meter_intervals.csv.gz',index=False,float_format='%.7f',compression={'method':'gzip','mtime':0})
write(pd.concat(allhours),'winter_hourly')
t=pd.DataFrame(weekly,columns='station winter cap_seconds hours n possible complete_hour_pct median_kWh p95_kWh maximum_kWh'.split())
write(t,'windows')
print(t.query("cap_seconds==1830 and hours==24").round(2).to_string(index=False))
print(q.groupby('station').usable.sum(),q.usable.sum())
