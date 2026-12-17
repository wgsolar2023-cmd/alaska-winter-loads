import pandas as pd,json,hashlib
from pathlib import Path
data=[];log=[]
for f in sorted(Path("School").glob("*.json")):
 k,y=f.stem.split('-');z=json.loads(f.read_text());a=z['data'];v=a['sensor_info']
 assert z['status']=='success' and a['reading_timezone']=='UTC' and v['units']=='kW' and v['sensor_id']==k
 d=pd.DataFrame(a['readings'],columns=['utc','power_kW']);d.utc=pd.to_datetime(d.utc,utc=True)
 assert d.utc.is_unique and d.utc.dt.minute.eq(30).all()
 t=pd.date_range(y+'-12-01 09:30',freq='h',periods=2160,tz='UTC')
 d=d.set_index('utc').reindex(t).rename_axis('utc').reset_index()
 d['AKST']=d.utc.dt.tz_convert('America/Anchorage');d['channel']=v['name'];d['winter']=int(y)
 data.append(d)
 log.append([str(f),v['name'],y,len(a['readings']),d.power_kW.count(),d.power_kW.min(),d.power_kW.median(),d.power_kW.max(),f'https://bms.ahfc.us/api/v1/readings/{k}/?timezone=UTC&start_ts={y}-12-01%2008:00&end_ts={int(y)+1}-03-01%2010:00',hashlib.sha256(f.read_bytes()).hexdigest()])
pd.concat(data).to_csv('Output/schools_hourly.csv',index=False)
pd.DataFrame(log,columns='path name winter downloaded observed_hours min_kW median_kW max_kW url sha256'.split()).to_csv('Output/school_info.csv',index=False)
