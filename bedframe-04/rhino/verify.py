import sys, json, pickle; sys.path.insert(0,'/home/claude/gh'); sys.path.insert(0,'/home/claude/bf04')
from split import load
from bf04_rules import layout, deform
import numpy as np, trimesh
from scipy.spatial import cKDTree
LIB=pickle.load(open('/home/claude/bf04/lib.pkl','rb'))
import os; os.chdir('/mnt/user-data/uploads/threejs-export/bedframe04/')
cfgs={}
for f in ['bf04_gh_variants.json','bf04_gh_variants2.json']:
  for k,v in json.load(open(f)).items(): cfgs[k]=v['cfg']
def tocfg(c):
  W,L=[int(x) for x in c['Bedframe 03:'][:-2].split('x')]; t=c.get('_t',{})
  return {'width':W,'length':L,'slat_height':int(c['Height slats [cm]:']),'headboard':c['Headboard:']=='Include Headboard',
   'lattenbodem':c['Lattenbodem']=='Include','mattress':'none' if c['Matras On/Off:']=='No Matrassen' else ('01' if c.get('Matras:')=='Matras 01' else '02'),
   'lamp':{'No Lamp':'none','Tubelight':'tubelight','Moonlight':'moonlight','Moonlight Smaller':'moonlight_small'}[c['Lamp:']],
   'lamp_side':{'Beide kanten':'both','Links':'left','Rechts':'right',None:'both'}[c.get('LampPosition:')],
   'nightstand':{'None':'none','Nachtkastje Klein':'klein','Nachtkastje Groot':'groot','Nachtplankje°04':'plank04','Nachtkastje°02|Bed°04':'ns02'}[c['Nightstand:']],
   'nightstand_left':t.get('Nightstand_Right',True),'nightstand_right':t.get('Nightstand_Left',True),
   'drawers':{'No lades':'none','Front':'front','Side':'side'}[c['Lades°04 position:']],
   'drawer_side':{'Drawers BackLeft':'back_left','Drawers BackRight':'back_right','Drawers FrontLeft':'front_left','Drawers FrontRight':'front_right',None:'front_left'}[c.get('Lades°04 Side:')]}
def sample(ms,n=60000):
  m=trimesh.util.concatenate(ms); return trimesh.sample.sample_surface(m,n)[0]
for v in sys.argv[1:]:
  cfg=tocfg(cfgs[v]); d=load(v)
  gh=[m for k in d for m in d[k]]
  mine=[]
  for name,part,spec,layer in layout(cfg):
    V,F=LIB[part]; nv=np.array(deform([tuple(p) for p in V],spec,rotate=False)); f=F[:,::-1] if spec.get('mirror_y') else F
    mine.append(trimesh.Trimesh(nv,f,process=False))
  A=sample(gh); B=sample(mine)
  da,_=cKDTree(B).query(A); db,_=cKDTree(A).query(B)
  ia=np.argsort(da)[-3:]; ib=np.argsort(db)[-3:]
  print('%-4s GH->mij p99 %.2f max %.2f | mij->GH p99 %.2f max %.2f'%(v,np.percentile(da,99),da.max(),np.percentile(db,99),db.max()),
        ' worst GH pt',np.round(A[ia[-1]],1),' worst mine pt',np.round(B[ib[-1]],1))
