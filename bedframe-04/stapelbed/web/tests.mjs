import { layout } from './bedframe04s.ts';
import { execSync } from 'child_process';
const cfgs=[{},{mattress_onder:'01',mattress_boven:'02',drawers:'side',drawer_slots:['front_left','back_right'],lamp_boven:'tubelight',lamp_onder:'moonlight',nightstand:'klein',ambient:true,panel_back:true,panel_head:true,panel_foot:true},
 {opbouw:'onder_breder',width:80,width_onder:160,length:210,mattress_onder:'02',mattress_boven:'01',lamp_onder:'tubelight',lamp_boven:'moonlight',valrand:'achter'},
 {opbouw:'hoogslaper',width:140,length:210,mattress_boven:'01',ladder:'voeteneinde',panel_back:true,ambient:true},
 {opbouw:'gelijk',width:120,length:210,ladder:'voor_hoofdeinde',slat_level:'hoog',mattress_onder:'01',mattress_boven:'01',lamp_onder:'tubelight'},
 {opbouw:'hoogslaper',bureau:false,ladder:'voor_hoofdeinde',valrand:'achter',lamp_boven:'tubelight'}];
let ok=true;
for(const c of cfgs){
  const js=layout(c).map(i=>[i.name,i.part,i.spec.x??[],i.spec.y??[],i.spec.z??[],!!i.spec.mirrorY,i.layer,i.spec.explode,i.spec.glb??null,i.spec.translate??null,i.spec.scale??null,i.spec.stage,i.spec.entry]);
  const py=JSON.parse(execSync(`cd /home/claude/bf04 && python3 -c 'import json,sys;from bf04s_rules import layout;print(json.dumps([[n,p,s.get("x",[]),s.get("y",[]),s.get("z",[]),bool(s.get("mirror_y")),l,s["explode"],s.get("glb"),s.get("translate"),s.get("scale"),s["stage"],s["entry"]] for n,p,s,l in layout(json.loads(sys.argv[1]))]))' '${JSON.stringify(c)}'`).toString());
  const f=(k,v)=>typeof v==='number'?+v.toFixed(6):v;
  const a=JSON.stringify(js,f), b=JSON.stringify(py,f);
  console.log(a===b?'GELIJK':'VERSCHIL', js.length);
  if(a!==b){ok=false; for(let i=0;i<Math.max(js.length,py.length);i++){const x=JSON.stringify(js[i],f),y=JSON.stringify(py[i],f); if(x!==y){console.log('TS',x);console.log('PY',y);break;}}}
}
process.exit(ok?0:1);
