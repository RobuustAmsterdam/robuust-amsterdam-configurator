import fs from 'fs';
import { Document, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { weld, simplify, quantize, meshopt, prune, dedup } from '@gltf-transform/functions';
import { MeshoptSimplifier, MeshoptEncoder } from 'meshoptimizer';
await MeshoptSimplifier.ready; await MeshoptEncoder.ready;
const src='/mnt/user-data/uploads/threejs-export/mattress_meshes', out='/home/claude/glb/out';
fs.mkdirSync(out,{recursive:true});
const COLORS={MB_Mattress:[0.88,0.86,0.82],MB_Mattress_Side:[0.08,0.1,0.15],MB_Mattress_Stitch:[0.7,0.67,0.62],MB_Mattress_Piping:[0.9,0.89,0.86]};
for (const f of fs.readdirSync(src).filter(x=>x.endsWith('.json')).sort()){
  const d=JSON.parse(fs.readFileSync(`${src}/${f}`));
  const doc=new Document(); const buf=doc.createBuffer(); const scene=doc.createScene('mattress');
  for (const [mat,g] of Object.entries(d.groups)){
    const p=new Float32Array(g.p), n=new Float32Array(g.n), idx=new Uint32Array(g.i);
    const uv=new Float32Array(p.length/3*2);
    for(let i=0;i<p.length/3;i++){const nx=Math.abs(n[3*i]),ny=Math.abs(n[3*i+1]),nz=Math.abs(n[3*i+2]);
      let a,b; if(nz>=nx&&nz>=ny){a=p[3*i];b=p[3*i+1];} else if(nx>=ny){a=p[3*i+1];b=p[3*i+2];} else {a=p[3*i];b=p[3*i+2];}
      uv[2*i]=a; uv[2*i+1]=b;}
    const prim=doc.createPrimitive()
      .setAttribute('POSITION',doc.createAccessor().setType('VEC3').setArray(p).setBuffer(buf))
      .setAttribute('NORMAL',doc.createAccessor().setType('VEC3').setArray(n).setBuffer(buf))
      .setAttribute('TEXCOORD_0',doc.createAccessor().setType('VEC2').setArray(uv).setBuffer(buf))
      .setIndices(doc.createAccessor().setType('SCALAR').setArray(idx).setBuffer(buf))
      .setMaterial(doc.createMaterial(mat).setBaseColorFactor([...COLORS[mat],1]).setRoughnessFactor(0.9).setMetallicFactor(0));
    const mesh=doc.createMesh(mat).addPrimitive(prim);
    scene.addChild(doc.createNode(mat).setMesh(mesh));
  }
  doc.getRoot().getAsset().extras={size_mm:d.size,model:d.model,height_mm:d.height,units:'mm',up:'Z',frame:d.frame,source:'rhino/setup_modular_bed.py MATTRESS_SOURCE+MATTRESS_SIDE_SOURCE (MD5 996e8c5004a935d03ed245b73e3aaa6b)'};
  await doc.transform(weld({tolerance:0.0001}), simplify({simplifier:MeshoptSimplifier, ratio:0.45, error:0.0004}), dedup(), prune({keepAttributes:true}),
    quantize({quantizePosition:14, quantizeNormal:10, pattern:/^(POSITION|NORMAL)$/}), meshopt({encoder:MeshoptEncoder, level:'high'}));
  const io=new NodeIO().registerExtensions([EXTMeshoptCompression,KHRMeshQuantization]).registerDependencies({'meshopt.encoder':MeshoptEncoder});
  const name=f.replace('.json','.glb'); await io.write(`${out}/${name}`,doc);
  const tris=doc.getRoot().listMeshes().map(m=>m.getName()+':'+(m.listPrimitives()[0].getIndices().getCount()/3));
  console.log(name, (fs.statSync(`${out}/${name}`).size/1024).toFixed(0)+' kB', tris.join(' '));
}
