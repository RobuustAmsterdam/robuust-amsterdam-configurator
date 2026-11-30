# Aanvullingen op de GH-onderdelen: ladebodems + metalen eindkappen/clips voor de Tubelight
import pickle, numpy as np, trimesh, rhino3dm as r
L=pickle.load(open('lib.pkl','rb'))
def box(x0,x1,y0,y1,z0,z1):
    b=trimesh.creation.box(bounds=[[x0,y0,z0],[x1,y1,z1]]); return b
def cyl(p0,p1,rad,sec=32):
    return trimesh.creation.cylinder(radius=rad, segment=[p0,p1], sections=sec)
def add_to(name, extra):
    V,F=L[name]; m=trimesh.util.concatenate([trimesh.Trimesh(V,F,process=False)]+extra); L[name]=(m.vertices,m.faces)
# 1. ladebodems: plaat 6 mm aan de onderkant van de ladebak (bak = onderdeel met 32 vlakken)
for name in ['lade_front','lade_side_right','lade_side_left']:
    V,F=L[name]; m=trimesh.Trimesh(V,F,process=True)
    bak=[p for p in m.split(only_watertight=False) if len(p.faces)==32][0]
    (x0,y0,z0),(x1,y1,z1)=bak.bounds
    add_to(name,[box(x0+0.05,x1-0.05,y0+0.05,y1-0.05,z0,z0+0.6)])
    print(name,'bodem',round(x0,1),round(x1,1),round(y0,1),round(y1,1),round(z0,1))
# 2. tubelight: eindkappen + 2 clips, apart onderdeel in framekleur
def tube_parts(name):
    V,F=L[name]; V=np.array(V)
    b0,b1=V.min(0),V.max(0); ext=b1-b0; ax=int(np.argmax(ext))
    other=[i for i in range(3) if i!=ax]
    # as-centrum: mediaan van de buis (zonder knopjes)
    c=(b0[other]+b1[other])/2.0; rad=min(ext[other])/2.0
    def pt(t,off=(0,0)):
        p=np.zeros(3); p[ax]=t; p[other[0]]=c[0]+off[0]; p[other[1]]=c[1]+off[1]; return p
    lo,hi=b0[ax],b1[ax]; cap=1.6
    parts=[cyl(pt(lo-0.15),pt(lo+cap),rad+0.22), cyl(pt(hi-cap),pt(hi+0.15),rad+0.22)]
    # clips: bij de knopjes, ring rond de buis + lipje richting bed (-/+Y)
    r_dist=np.linalg.norm(V[:,other]-c,axis=1); kn=V[r_dist>rad+0.25]
    ts=sorted(set(np.round(kn[:,ax]/4)*4))
    sgn=-1 if V[:,1].mean()>0 else 1   # clip richting het bed
    for t in [kn[np.abs(kn[:,ax]-tt)<3][:,ax].mean() for tt in ts]:
        parts.append(cyl(pt(t-0.7),pt(t+0.7),rad+0.25))
        lip=pt(t); lip2=lip.copy(); lip2[1]+=sgn*(rad+0.9)
        parts.append(cyl(lip,lip2,0.55,16))
    m=trimesh.util.concatenate(parts); return m
for s in ('pos','neg'):
    for base in ('tube_hb','tube_free'):
        m=tube_parts(base+'_'+s); L[base+'_caps_'+s]=(m.vertices,m.faces)
        print(base+'_caps_'+s, np.round(m.bounds.flatten(),1))
pickle.dump(L,open('lib.pkl','wb'))
f=r.File3dm(); f.Settings.ModelUnitSystem=r.UnitSystem.Centimeters
for k,(V,F) in L.items():
    rm=r.Mesh()
    for p in V: rm.Vertices.Add(float(p[0]),float(p[1]),float(p[2]))
    for a,b,c in F: rm.Faces.AddFace(int(a),int(b),int(c))
    rm.Normals.ComputeNormals(); rm.Compact()
    at=r.ObjectAttributes(); at.Name=k; f.Objects.AddMesh(rm,at)
f.Write('/home/claude/bf04/bf04_library.3dm',7); print('lib ok')
