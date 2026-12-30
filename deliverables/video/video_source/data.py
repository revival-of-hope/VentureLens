import sys,json,numpy as np,pandas as pd
from pathlib import Path
root=Path('../../..').resolve();sys.path.insert(0,str(root/'code'))
from venturelens.models import predict_saved,linear_saved
p=pd.read_csv(root/'data/processed/company_year.csv')
m=pd.read_csv(root/'data/processed/model_samples.csv')
y=p[p.fiscal_year==2025].sort_values('period_end').drop_duplicates('cik',keep='last').query('startup')
cols=['revenue_recent','assets_recent','net_income_recent']
print(len(y),y.revenue_recent.median(),y.profitable.sum(),(y.revenue_recent==0).sum(),len(y.dropna(subset=cols)),p.cik.nunique())
def trans(d):
 a=d[cols].values
 return (np.sign(a)*np.log1p(abs(a))).tolist()
g=p[p.cik==1706024].sort_values('fiscal_year')
r=g.iloc[-1]
out=dict(cloud=trans(y.dropna(subset=cols)),track=trans(g),years=g.fiscal_year.tolist())
for task in ['regression','classification']:
 reg=task=='regression';s=json.load(open(root/f'artifacts/{task}_parameters.json'))
 x,a=[np.linspace(*s['ranges'][k],55) for k in s['features'][:2]]
 xx,yy=np.meshgrid(x,a)
 d=m.merge(pd.read_csv(root/f'artifacts/{task}_predictions.csv')[['sample_id','model_prediction']],on='sample_id')
 assert np.allclose(linear_saved(d,s) if reg else predict_saved(d,s),d.model_prediction)
 grids=[]
 for state in [0,1]:
  z=pd.DataFrame(dict(log_revenue=xx.ravel(),log_assets=yy.ravel(),profitable_t=state))
  val=linear_saved(z,s) if reg else predict_saved(z,s)
  grids.append(np.asarray(val).reshape(55,55).tolist())
 d['z']=np.log1p(d.revenue_target) if reg else d.profitable_target
 d['fit']=linear_saved(d,s) if reg else predict_saved(d,s)
 lab=pd.DataFrame(dict(log_revenue=np.log1p(r.revenue_recent),log_assets=np.log1p(r.assets_recent),profitable_t=[0.,1.]))
 result=predict_saved(lab,s)
 print(task,result)
 out[task]=dict(grid=grids,xy=[x[-1],a[-1]],lab=lab.iloc[0,:2].tolist(),result=result.tolist(),dots=d[['log_revenue','log_assets','z','fit','profitable_t']].values.tolist())
Path('geometry.json').write_text(json.dumps(out,allow_nan=False))


