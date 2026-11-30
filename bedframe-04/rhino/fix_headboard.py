# Hoofdbordpaneel als één doorlopend vlak: kapvlakken bij y=±43.7 weg, middenstuk opnieuw uit het randprofiel, alles lassen.
import pickle, trimesh, numpy as np
def run(L):
    V,F=L['headboard']; m=trimesh.Trimesh(V,F,process=True)
    parts=m.split(only_watertight=False)
    rest=[p for p in parts if len(p.faces) not in (606,326)]
    def open_side(p, y0):
        keep=~np.all(np.abs(p.vertices[p.faces][:,:,1]-y0)<1e-3,axis=1)
        q=trimesh.Trimesh(p.vertices,p.faces[keep],process=True); return q
    sN=open_side([p for p in parts if len(p.faces)==606 and p.bounds[1][1]<0][0], -43.7)
    sP=open_side([p for p in parts if len(p.faces)==606 and p.bounds[0][1]>0][0], 43.7)
    o=sN.outline(); loop=[e for e in o.entities if np.allclose(o.vertices[e.points][:,1],-43.7,atol=1e-3)][0]
    ring=o.vertices[loop.points]
    if np.allclose(ring[0],ring[-1]): ring=ring[:-1]
    ring2=ring.copy(); ring2[:,1]=43.7
    n=len(ring); verts=np.vstack([ring,ring2]); faces=[]
    for i in range(n):
        j=(i+1)%n; faces+= [[i,j,n+j],[i,n+j,n+i]]
    mid=trimesh.Trimesh(verts,np.array(faces),process=False)
    panel=trimesh.util.concatenate([sN,mid,sP]); panel.merge_vertices(digits_vertex=3)
    trimesh.repair.fix_normals(panel)
    print('paneel: watertight',panel.is_watertight,'faces',len(panel.faces), 'volume',round(panel.volume,1))
    new=trimesh.util.concatenate(rest+[panel]); L['headboard']=(new.vertices,new.faces)
    return panel
if __name__=='__main__':
    L=pickle.load(open('lib.pkl','rb')); run(L)
