# Bouwt bf04_library.3dm: referentie-onderdelen uit de GH-uitvoer (cm, oorsprong midden bed, hoofdeinde -X)
import sys; sys.path.insert(0,'/home/claude/gh')
from split import load
import numpy as np, trimesh, rhino3dm as r, json
D={v:load(v) for v in ['v1','v2','v3','v4','v5','v6','v9','v10']}
lib={}
def comps(v,disp='disp05'): return D[v][disp][0].split(only_watertight=False) if len(D[v][disp])==1 else D[v][disp]
def add(name, meshes):
  m=trimesh.util.concatenate(list(meshes)); lib[name]=m; return m
def sel(v, f, disp='disp05'): return [p for p in comps(v,disp) if f(p.bounds, len(p.faces))]
# frame (v1, ref 200x160 H25): alles
add('frame', comps('v1'))
# headboard (v5, 200x160 H40)
HB={1074,606,326,216,556}
add('headboard', sel('v5', lambda b,n: n in HB and b[1][0] < -90))
# matrassen
add('matras01', D['v1']['disp03']); add('matras02', D['v5']['disp03'])
# lat (v1, H25): helft -Y en helft +Y, x tussen -96 en -89
for side,cond in (('neg',lambda b: b[1][1] < 0),('pos',lambda b: b[0][1] > 0)):
  ms=[m for k in ('disp00','disp01','disp02') for m in D['v1'][k] if m.bounds[0][0] > -96.05 and m.bounds[1][0] < -88.95 and cond(m.bounds)]
  add('lat_'+side, ms)
# nachtkastjes: per zijde (pos/neg Y)
def ns(name, v, xr, cnts):
  for side,sg in (('pos',1),('neg',-1)):
    add(name+'_'+side, sel(v, lambda b,n: n in cnts and xr[0]-0.5 <= b[0][0] and b[1][0] <= xr[1]+0.5 and sg*b[0][1] > 0 and sg*b[1][1] > 0 and abs(b[0][1] if sg>0 else b[1][1]) > 70))
ns('ns_klein','v2',(-95.4,-65.0),{1346,2})
ns('ns_groot','v9',(-103,-65),{1346,2})
ns('ns_plank','v6',(-105.4,-69.6),{1244})
ns('ns_02','v5',(-94.5,-64.5),{758,250,2})
# lampen (disp04: losse objecten)
def lamp(name, v, sides):
  for m in D[v]['disp04']:
    s='pos' if m.bounds[0][1] > 0 else 'neg'
    if s in sides: add(name+'_'+s, [m])
lamp('tube_hb','v2',('pos','neg')); lamp('tube_free','v6',('pos','neg'))
lamp('moon_hb','v3',('pos',)); lamp('moon_free','v10',('pos','neg'))
lamp('moons_hb','v5',('pos','neg')); lamp('moons_free','v4',('neg',))
# lades
DR={32,72,124}
add('lade_front', sel('v2', lambda b,n: n in DR and b[0][0] > 15))
add('lade_side_right', sel('v4', lambda b,n: n in DR and b[0][0] > 0.5 and b[0][1] > 0))
add('lade_side_left', sel('v5', lambda b,n: n in DR and b[1][0] < 1.5 and b[0][1] > 0))
f=r.File3dm(); f.Settings.ModelUnitSystem=r.UnitSystem.Centimeters
info={}
for k,m in lib.items():
  rm=r.Mesh()
  for p in m.vertices: rm.Vertices.Add(float(p[0]),float(p[1]),float(p[2]))
  for a,b,c in m.faces: rm.Faces.AddFace(int(a),int(b),int(c))
  rm.Normals.ComputeNormals(); rm.Compact()
  at=r.ObjectAttributes(); at.Name=k; f.Objects.AddMesh(rm,at)
  info[k]=[len(m.faces), np.round(m.bounds.flatten(),2).tolist()]
  print('%-16s %6d'%(k,len(m.faces)), np.round(m.bounds.flatten(),1))
f.Write('/home/claude/bf04/bf04_library.3dm',7)
import pickle; pickle.dump({k:(m.vertices,m.faces) for k,m in lib.items()}, open('/home/claude/bf04/lib.pkl','wb'))
