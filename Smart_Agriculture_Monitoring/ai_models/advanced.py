import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from PIL import Image
from pathlib import Path
import csv
rng=np.random.default_rng(42)
x=rng.uniform([5,15,30],[8,40,95],(600,3)); y=np.where((x[:,1]>25)&(x[:,2]>70),'Rice',np.where(x[:,1]<25,'Wheat','Maize'))
crop_model=RandomForestClassifier(n_estimators=50,random_state=42).fit(x,y)
z=rng.uniform([0.1,20,15,0],[20,90,40,250],(600,4)); target=z[:,0]*(1.5+z[:,1]*.025+z[:,3]*.008-abs(z[:,2]-26)*.035)
yield_model=RandomForestRegressor(n_estimators=60,random_state=42).fit(z,target)
def features(im):
 a=np.asarray(im.convert('RGB').resize((96,96)),dtype=float)/255; r,g,b=a.transpose(2,0,1); return [float(np.mean((g>r*1.15)&(g>b*1.15))),float(np.mean((r>.3)&(r>g*1.15))),float(np.mean((r>.45)&(g>.4)&(b<.35))),float(a.std())]
def disease(im):
 f=features(im); root=Path(__file__).parents[1]/'datasets/plant_images'; X=[]; Y=[]
 for p in root.glob('*/*'):
  try:
   with Image.open(p) as sample: X.append(features(sample)); Y.append(p.parent.name)
  except Exception: continue
 if len(set(Y))>=2 and len(Y)>=10:
  model=RandomForestClassifier(n_estimators=50,random_state=42).fit(X,Y); return {'result':str(model.predict([f])[0]),'method':'User dataset classifier; not validated'}
 return {'result':'Visible discoloration' if f[1]+f[2]>.2 else 'No strong discoloration detected','method':'Color screening only; not disease diagnosis. Add labeled images to enable ML.'}
