# Bouwt de onderdelenbibliotheek (lib.pkl + bf04_library.3dm) uit de GH-referentie (lib_orig.pkl, van make_library.py):
#  - frame opgesplitst in losse onderdelen (voor uit-elkaar-weergave)
#  - hoofdbordpaneel als één doorlopend vlak (fix_headboard)
#  - tubelight volgens de GH-brep Lamp 01 (fix_tube)
#  - ladebodems
import pickle, numpy as np, trimesh, rhino3dm as r
import fix_headboard, fix_tube, fix_moon
L=pickle.load(open('lib_orig.pkl','rb'))
fix_headboard.run(L); fix_tube.run(L); fix_moon.run(L)
for k in ('matras01','matras02'): L.pop(k, None)
# hoofdbord: staanders zijn losse onderdelen (+ hun kleine bevestigingsdelen), paneel apart
V,F=L.pop('headboard'); hb=trimesh.Trimesh(V,F,process=True); grp={'headboard_paneel':[],'headboard_staander_pos':[],'headboard_staander_neg':[]}
for p in hb.split(only_watertight=False):
    w=p.bounds[1][1]-p.bounds[0][1]
    if w > 60: grp['headboard_paneel'].append(p)
    else: grp['headboard_staander_'+('pos' if p.bounds.mean(0)[1] > 0 else 'neg')].append(p)
for k,ps in grp.items():
    m=trimesh.util.concatenate(ps); L[k]=(m.vertices,m.faces); print(k,len(ps),'delen', np.round(m.bounds.flatten(),1))   # matras = stapelbed-matras (mattress_meshes / GLB)
# ladebodems (bak = deel met 32 vlakken is een rand zonder bodem)
for name in ['lade_front','lade_side_right','lade_side_left']:
    V,F=L[name]; m=trimesh.Trimesh(V,F,process=True)
    bak=[p for p in m.split(only_watertight=False) if len(p.faces)==32][0]
    (x0,y0,z0),(x1,y1,z1)=bak.bounds
    b=trimesh.creation.box(bounds=[[x0+0.05,y0+0.05,z0],[x1-0.05,y1-0.05,z0+0.6]])
    m2=trimesh.util.concatenate([trimesh.Trimesh(V,F,process=False),b]); L[name]=(m2.vertices,m2.faces)
# lades: windingsrichting per deel consistent naar buiten (anders verdwijnen zij- en achterwand bij FrontSide-rendering)
for name in ['lade_front','lade_side_right','lade_side_left']:
    V,F=L[name]; parts=trimesh.Trimesh(V,F,process=True).split(only_watertight=False)
    for p in parts: trimesh.repair.fix_normals(p, multibody=True)
    m=trimesh.util.concatenate(parts); L[name]=(m.vertices,m.faces)
# eenheidsblok voor gegenereerde balken (deform met 2 breekpunten per as: 0 -> min, 1 -> max)
b=trimesh.creation.box(bounds=[[0,0,0],[1,1,1]]); L['balk']=(b.vertices,b.faces)
# frame opsplitsen (referentie 200x160): hoeken |x|>=63.7 & |y|>=43.7
V,F=L.pop('frame'); fr=trimesh.Trimesh(V,F,process=True)
groups={}
for p in fr.split(only_watertight=False):
    c=p.bounds.mean(0); n=len(p.faces); sx='v' if c[0]>0 else 'h'; sy='l' if c[1]>0 else 'r'   # h=hoofd(-X) v=voet(+X), l=+Y r=-Y
    if n==4210: k='frame_middenpoot'
    elif n==2778: k='frame_middenligger'
    elif n==1834: k='frame_hoek_'+sx+sy        # hoekprofiel (lattensteun) is vastgelast in de poot
    elif abs(c[0])>=60 and abs(c[1])>=40: k='frame_hoek_'+sx+sy
    elif abs(c[1])>70: k='frame_ligger_zij_'+sy
    elif abs(c[0])>90: k='frame_ligger_kop_'+sx
    else: raise Exception(('onbekend', n, c))
    groups.setdefault(k,[]).append(p)
for k,ps in sorted(groups.items()):
    m=trimesh.util.concatenate(ps); L[k]=(m.vertices,m.faces); print('%-24s %5d'%(k,len(m.faces)), np.round(m.bounds.flatten(),1))
# gewogen normalen (vlakke delen exact vlak, afrondingen vloeiend); hoekpunten gesplitst per normaal
import weighted_normals
NRM={}
for k,(V,F) in list(L.items()):
    V2,F2,N2=weighted_normals.compute(np.asarray(V,float),np.asarray(F))
    L[k]=(V2,F2); NRM[k]=N2
pickle.dump(L,open('lib.pkl','wb')); pickle.dump(NRM,open('lib_normals.pkl','wb'))
f=r.File3dm(); f.Settings.ModelUnitSystem=r.UnitSystem.Centimeters
for k,(V,F) in L.items():
    rm=r.Mesh()
    for p in V: rm.Vertices.Add(float(p[0]),float(p[1]),float(p[2]))
    for a,b,c in F: rm.Faces.AddFace(int(a),int(b),int(c))
    for n in NRM[k]: rm.Normals.Add(float(n[0]),float(n[1]),float(n[2]))
    at=r.ObjectAttributes(); at.Name=k; f.Objects.AddMesh(rm,at)
f.Write('bf04_library.3dm',7); print('onderdelen',len(L))
