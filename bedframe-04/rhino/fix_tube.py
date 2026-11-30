# Tubelight opnieuw opgebouwd volgens de GH-brep "Lamp 01": opaal buis Ø4 x 30, metalen eindflenzen Ø4,8 (1,7 mm),
# twee ronde montagenokken Ø2,2 op z=6 en z=24 die tegen staander/ligger vallen. Lokaal: as = Z, buis-hart (0,-2), nokken naar +y.
import numpy as np, trimesh
def cyl(r, z0, z1, c=(0,-2), axis='z', sec=48):
    m=trimesh.creation.cylinder(radius=r, height=z1-z0, sections=sec)
    if axis=='z': m.apply_translation([c[0], c[1], (z0+z1)/2])
    else:  # as langs y, c=(x,z)
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0])); m.apply_translation([c[0], (z0+z1)/2, c[1]])
    return m
def local():
    glow=cyl(2.0, 0.17, 29.83)
    metal=[cyl(2.4, 0.0, 0.17), cyl(2.4, 29.83, 30.0), cyl(1.9, 0.17, 0.35), cyl(1.9, 29.65, 29.83)]
    for z in (6.0, 24.0):
        metal.append(cyl(1.1, -0.45, 0.1, c=(0, z), axis='y', sec=32))   # nok: van buiswand tot montagevlak (y=0,1)
    metal.append(trimesh.creation.box(bounds=[[-0.67,-0.30,4.9],[0.67,-0.15,25.1]]))  # kabelstrip achterzijde
    return glow, trimesh.util.concatenate(metal)
MAPS = {  # lokaal (x,y,z) -> wereld cm, afgeleid uit de GH-uitvoer (v2 / v6)
 'tube_hb_pos':   lambda p: np.c_[-101+p[:,0],  89.7-p[:,1], 83+p[:,2]],
 'tube_hb_neg':   lambda p: np.c_[-101-p[:,0], -89.7+p[:,1], 83+p[:,2]],
 'tube_free_pos': lambda p: np.c_[-65+p[:,2],   89.7-p[:,1], 41+p[:,0]],
 'tube_free_neg': lambda p: np.c_[-65+p[:,2],  -89.7+p[:,1], 41-p[:,0]],
}
def place(m, key):
    v=MAPS[key](m.vertices); f=m.faces.copy()
    t=trimesh.Trimesh(v,f,process=False)
    if np.linalg.det(np.array([MAPS[key](np.eye(3))[i]-MAPS[key](np.zeros((1,3)))[0] for i in range(3)]))<0: t.invert()
    return t
def run(L):
    g,mt=local()
    for k in MAPS:
        a=place(g,k); b=place(mt,k)
        L[k]=(a.vertices,a.faces); L[k.replace('tube_','tube_').replace('_pos','_caps_pos').replace('_neg','_caps_neg')]=(b.vertices,b.faces)
        print(k, np.round(a.bounds.flatten(),2), '| metaal', np.round(b.bounds.flatten(),2), a.volume>0, b.volume>0)
