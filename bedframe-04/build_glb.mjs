import fs from 'fs';
import { Document, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { meshopt, prune, dedup, reorder } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
await MeshoptEncoder.ready;
const lib=JSON.parse(fs.readFileSync('/home/claude/bf04/lib.json'));
const doc=new Document(); const buf=doc.createBuffer(); const scene=doc.createScene('bedframe04_parts');
const MATS={B4_Frame:[0.024,0.024,0.024,0.25,0.45],B4_Wood:[0.70,0.51,0.27,0,0.65],B4_Mattress:[0.9,0.89,0.86,0,0.86],B4_Lamp:[0.97,0.8,0.47,0,0.2]};
const mats={}; for(const [n,[r,g,b,m,ro]] of Object.entries(MATS)){mats[n]=doc.createMaterial(n).setBaseColorFactor([r,g,b,1]).setMetallicFactor(m).setRoughnessFactor(ro); if(n==='B4_Lamp') mats[n].setEmissiveFactor([1,0.9,0.7]);}
const matOf=k=>k.startsWith('lat_')?'B4_Wood':k.startsWith('matras')?'B4_Mattress':(/^(tube|moon|moons)_(hb|free)_(pos|neg)$/.test(k)?'B4_Lamp':'B4_Frame');
for(const [k,g] of Object.entries(lib)){
  const prim=doc.createPrimitive().setAttribute('POSITION',doc.createAccessor().setType('VEC3').setArray(new Float32Array(g.p)).setBuffer(buf))
    .setAttribute('NORMAL',doc.createAccessor().setType('VEC3').setArray(new Float32Array(g.n)).setBuffer(buf))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(g.i)).setBuffer(buf)).setMaterial(mats[matOf(k)]);
  scene.addChild(doc.createNode(k).setMesh(doc.createMesh(k).addPrimitive(prim)));
}
doc.getRoot().getAsset().extras={units:'cm',up:'Z',origin:'midden bed, hoofdeinde -X, links (liggend) = +Y',reference:'part = referentiegeometrie met gewogen normalen; vervorm met bedframe04.ts layout()+deform()+deformNormals(); normalen NIET herberekenen',source:'Grasshopper 0409-bedframe-04.gh via rhino/make_library.py + patch_library.py'};
await doc.transform(dedup(), prune(), meshopt({encoder:MeshoptEncoder, level:'medium', quantizePosition:16}));
const io=new NodeIO().registerExtensions([EXTMeshoptCompression,KHRMeshQuantization]).registerDependencies({'meshopt.encoder':MeshoptEncoder});
await io.write('/home/claude/bf04/bf04_parts.glb',doc);
const nodes=doc.getRoot().listNodes().filter(n=>{const t=n.getTranslation(),s=n.getScale();return t.some(v=>v!==0)||s.some(v=>v!==1)});
console.log((fs.statSync('/home/claude/bf04/bf04_parts.glb').size/1024).toFixed(0)+' kB', 'nodes with transform:',nodes.length);
