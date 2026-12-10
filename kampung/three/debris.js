import * as T from './three.module.min.js';
import {color} from './world.js';

// Folded leaf and lightly bent paper, neither camera-facing nor a flat
// billboard. They go through the ordinary world depth/fog path.
function piece(leaf,size,phase,tone) {
  const a=.053*Math.sin(phase*3), b=.08*Math.cos(phase);
  const rim=leaf ? [
    [-.49,-.035,.008],[-.25,-.19+b,.016],[.07,-.18,.014],[.36,-.09,-.003],
    [.52,a,-.04],[.27,.11+a,-.015],[-.04,.196+a,.01],[-.31,.125,.016]
  ] : [
    [-.48,-.32,-.012],[.25,-.31,-.018],[.5,-.26,.02],[.45,.11,.044],
    [.375,.30,.065],[-.21,.32,.033],[-.48,.26,-.018]
  ];
  const c=[leaf?-.10:.0,leaf?.015:0,leaf?.054:.008];
  const pts=[],colors=[];
  const dark=new T.Color(0x35251c);
  for(let i=0;i<rim.length;i++) {
    const tint=tone.clone().lerp(dark,leaf?(i<4?.24:.10)+.063*Math.sin(i+phase):i===3?.19:.045);
    for(const [x,z,y] of [c,rim[i],rim[(i+1)%rim.length]]) {
      pts.push(x*size,y*size,z*size);
      colors.push(tint.r,tint.g,tint.b);
    }
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(pts,3));
  g.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  g.computeVertexNormals();
  return g;
}

export function buildDebris(root,rows,palette) {
  if(!rows?.length)return ()=>{};
  const dry=color(palette.dry), straw=color(palette.seed), ink=color(palette.ink);
  const material=new T.MeshBasicMaterial({side:T.DoubleSide,vertexColors:true});
  const pieces=rows.map(([kind,size,phase,override])=>{
    const leaf=kind==='leaf';
    const base=override ? new T.Color(override) :
      leaf ? dry.clone().lerp(straw,.29+.19*Math.sin(phase)).lerp(ink,.19+.13*Math.cos(phase)) :
             straw.clone().lerp(dry,.31).lerp(ink,.08);
    const m=new T.Mesh(piece(leaf,size,phase,base),material);
    root.add(m);
    return m;
  });
  return poses=>{
    if(!poses?.length)return;
    for(let i=0;i<pieces.length;i++){
      const [x,y,z,pitch,yaw,roll]=poses[i], mesh=pieces[i];
      mesh.position.set(x,y,z);
      mesh.rotation.set(pitch,yaw,roll,'YXZ');
    }
  };
}
