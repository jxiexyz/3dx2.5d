import * as T from './three.module.min.js';
import {color} from './world.js';

const radians=x=>x*Math.PI/180;
function frameLook(env,p,scene,root,renderer){
  const look=env?.look;
  if(!look){
    renderer.shadowMap.enabled=false;
    return ()=>{};
  }
  const a=radians(look.yaw??-42), b=radians(look.elevation??34);
  const [x,z]=look.shadow_center??[0,0];
  const warmth=look.warmth??.46;
  const shine=new T.Color(p.night?'#adcae3':'#fff8df').lerp(new T.Color('#f4bd82'),warmth*.65);
  const rise=52.;
  const sun=new T.DirectionalLight(shine,look.key??1.08);
  sun.target.position.set(x,0,-z);
  sun.position.set(x+rise*Math.sin(a)*Math.cos(b),rise*Math.sin(b),-z-rise*Math.cos(a)*Math.cos(b));
  scene.add(sun,sun.target);
  scene.add(new T.HemisphereLight(p.night?0xc5d9ed:0xfff7e7,p.night?0xa39881:0xd7bd98,look.fill??.92));
  const use=Boolean(look.shadows);
  renderer.shadowMap.enabled=use;
  if(use) {
    // Standard Three.js soft directional depth shadow; keep a stable
    // authored stage box instead of following the camera every frame.
    renderer.shadowMap.type=T.PCFShadowMap;
    sun.castShadow=true;
    sun.shadow.mapSize.set(1024,1024);
    sun.shadow.intensity=.62;
    sun.shadow.bias=-.00085;
    sun.shadow.normalBias=.028;
    sun.shadow.radius=2.7;
    sun.shadow.camera.near=.7;
    sun.shadow.camera.far=120.;
    const s=(look.shadow_size??29)*.5;
    Object.assign(sun.shadow.camera,{left:-s,right:s,bottom:-s,top:s});
    sun.shadow.camera.updateProjectionMatrix();
  }
  const [near,far]=look.fog??[scene.fog.near,scene.fog.far];
  return frame=>{
    const drift=(look.drift??0.)*Math.sin(frame.time*.51+1.3);
    scene.fog.near=near+drift*3.2;
    scene.fog.far=far+drift*7.0;
    sun.intensity=(look.key??1.08)*(1.-.25*(frame.weather?.cloud??0.));
  };
}
export {frameLook};

// Authorial silhouettes, not an imported asset library. Roots are built once;
// the normal shared foliage shader moves leaf/branch vertices on the same clock.
function random(seed){
  let state=seed>>>0;
  return ()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296);
}
function stem(mesh,a,b,r,q,col){
  const n=6;
  for(let j=0;j<n;j++){
    const u=2*Math.PI*j/n, v=2*Math.PI*(j+1)/n;
    const offset=(p,t,s)=>[p[0]+Math.cos(t)*s,p[1],p[2]+Math.sin(t)*s];
    mesh.quad(offset(a,u,r),offset(a,v,r),offset(b,v,q),offset(b,u,q),
      col.clone().multiplyScalar(.82+.19*j/(n-1)));
  }
}
function frond(mesh,at,a,l,w,high,tone,jags){
  const u=Math.cos(a),v=Math.sin(a), pairs=[];
  const sections=[0,.22,.47,.71,.90,1];
  for(let i=0;i<sections.length;i++){
    const t=sections[i], bend=Math.sin(t*2.8)*l*.14-l*.12*t*t;
    const cx=at[0]+u*l*t,cz=at[2]+v*l*t,cy=at[1]+high*t+bend;
    const spread=Math.sin(Math.PI*t)*w;
    const d=(i%2===0?jags:1)*spread;
    pairs.push([[cx-v*d,cy-spread*.22,cz+u*d],[cx,cy,cz],[cx+v*spread,cy-spread*.24,cz-u*spread]]);
  }
  for(let j=1;j<pairs.length;j++){
    const [l,m,r]=pairs[j-1],[q,b,h]=pairs[j];
    mesh.quad(l,q,b,m,tone.clone().multiplyScalar(.91));
    mesh.quad(m,b,h,r,tone);
  }
}
function crown(mesh,x,y,z,rx,ry,rz,col,turn){
  const n=7,lower=[],belt=[],upper=[];
  for(let j=0;j<n;j++){
    const t=turn+2*Math.PI*j/n;
    const u=Math.cos(t)*rx, v=Math.sin(t)*rz;
    lower.push([x+u*.67,y-ry*.44,z+v*.67]);
    belt.push([x+u*(.94+.1*Math.sin(j*2.7)),y+ry*Math.sin(j*1.54)*.29,z+v]);
    upper.push([x+u*.57,y+ry*(.54+.13*Math.cos(j*4.1)),z+v*.57]);
  }
  for(let j=0;j<n;j++){
    const k=(j+1)%n, f=.88+(j%3)*.048;
    mesh.quad(lower[j],lower[k],belt[k],belt[j],col.clone().multiplyScalar(.76*f));
    mesh.quad(belt[j],belt[k],upper[k],upper[j],col.clone().multiplyScalar(f));
    mesh.tri(upper[j],upper[k],[x+.08,y+ry*.80,z-.06],col.clone().multiplyScalar(1.03));
    mesh.tri(lower[k],lower[j],[x,y-ry*.62,z],col.clone().multiplyScalar(.74*f));
  }
}
export function grove(mesh,g,p){
  const {x,y,z,height:h,yaw,kind,hue,seed}=g;
  const width=g.width;
  const rng=random(seed),pal=color(g.leaf??p.leaf),
       tips=g.leaf?pal.clone().lerp(color(p.seed),.35):color(p.seed),
       bark=g.stem?color(g.stem):color(p.bund_edge).lerp(color(p.trim),.52);
  const varied=pal.clone().lerp(tips,.12+.23*hue);
  mesh.rootY=y;
  if(kind==='banana') {
    mesh.fiber=0;
    const bottom=[x,y-.038,z],top=[x+.10*width,y+h*.68,z-.075*width];
    stem(mesh,bottom,top,h*.047,h*.029,bark.clone().lerp(varied,.48));
    for(let j=0;j<7;j++){
      const a=yaw+j*2.39996+(rng()-.5)*.25;
      const start=[top[0],top[1]+(.12-rng()*.14)*h,top[2]];
      frond(mesh,start,a,h*(.47+rng()*.26)*width,h*(.075+rng()*.045)*width,
        h*(rng()*.5-.22),varied.clone().lerp(tips,rng()*.29),j%3===1?.67:.93);
    }
  } else if(kind==='bamboo') {
    mesh.fiber=h*.85;
    for(let j=0;j<5;j++){
      const a=yaw+j*2.39996, dx=Math.cos(a),dz=Math.sin(a);
      const b=[x+dx*.13,y-.03,z+dz*.14];
      const l=h*(.77+rng()*.28);
      const middle=[b[0]+dx*h*.033,y+l*.56,b[2]+dz*h*.034];
      const tip=[b[0]+dx*h*.085,y+l,b[2]+dz*h*.094];
      const tone=bark.clone().lerp(varied,.44+rng()*.34);
      stem(mesh,b,middle,l*.011,l*.008,tone);
      stem(mesh,middle,tip,l*.008,l*.004,tone);
      for(let n=0;n<5;n++){
        const t=.20+.18*n,xx=T.MathUtils.lerp(middle[0],tip[0],t), yy=T.MathUtils.lerp(middle[1],tip[1],t), zz=T.MathUtils.lerp(middle[2],tip[2],t);
        const fan=yaw+n*2.31+j;
        for(let k=0;k<5;k++){
          const fl=fan+k*.51;
          const at=[xx+Math.cos(fl)*h*.035*k,yy+.11*k,zz+Math.sin(fl)*h*.039*k];
          frond(mesh,at,fl,h*(.10+.061*rng())*width,h*.014,h*.036,varied.clone().lerp(tips,rng()*.19),.96);
        }
      }
    }
  } else {
    mesh.fiber=h*.90;
    const foot=[x,y-.05,z],neck=[x+.07,y+h*.49,z-.08],rad=h*.042*width;
    stem(mesh,foot,neck,rad,rad*.61,bark);
    for(let j=0;j<5;j++){
      const a=yaw+j*2.39996, dx=Math.cos(a),dz=Math.sin(a);
      const s=.19+rng()*.107;
      const b=[x+dx*h*s*.46,y+h*(.64+rng()*.10),z+dz*h*s*.41];
      const c=[x+dx*h*s,y+h*(.67+rng()*.155),z+dz*h*s];
      stem(mesh,neck,b,rad*.43,rad*.30,bark);stem(mesh,b,c,rad*.27,rad*.092,bark);
      const col=varied.clone().lerp(tips,rng()*.17);
      crown(mesh,c[0],c[1],c[2],h*(.14+rng()*.064)*width,h*.124,h*.152*width,col,a);
      crown(mesh,c[0]+dx*h*.079,c[1]-h*.07,c[2]+dz*h*.10,
        h*.12*width,h*.101,h*.102*width,col.clone().multiplyScalar(.93),a+.49);
      if(j%2===0)crown(mesh,b[0],b[1]+h*.14,b[2],h*.13*width,h*.115,h*.123*width,col,a+.11);
    }
    crown(mesh,neck[0],y+h*.94,neck[2],h*.17*width,h*.094,h*.16*width,varied,yaw+.2);
  }
}

export function terrace(mesh,root,row,p,look){
  const g=new T.BufferGeometry(),vertices=[],outline=row.outline.map(x=>new T.Vector2(...x));
  for(const tri of T.ShapeUtils.triangulateShape(outline,[]))
    for(const i of tri)vertices.push(row.outline[i][0],row.level,row.outline[i][1]);
  g.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
  g.computeVertexNormals();
  const material=look?new T.MeshLambertMaterial({color:color(row.tone),side:T.DoubleSide}):
                        new T.MeshBasicMaterial({color:color(row.tone),side:T.DoubleSide});
  const clock={value:0},wind={value:0};
  material.customProgramCacheKey=()=> 'terrace-water-1';
  material.onBeforeCompile=shader=>{
    shader.uniforms.envClock=clock;shader.uniforms.envWind=wind;
    shader.uniforms.envSeed={value:row.seed*.029};
    shader.uniforms.envSky={value:color(p.sky_horizon)};
    shader.vertexShader='varying vec3 basinPoint;\n'+shader.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\nbasinPoint=(modelMatrix*vec4(position,1.)).xyz;');
    shader.fragmentShader='uniform float envClock,envWind,envSeed; uniform vec3 envSky; varying vec3 basinPoint;\n'+
      shader.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n'+
        'vec3 eye=cameraPosition-basinPoint; float f=1.-clamp(abs(eye.y)/max(.1,length(eye)),0.,1.);\n'+
        'float w0=basinPoint.x*6.3+basinPoint.z*9.2+sin(basinPoint.x*.96+envSeed)*.68-envClock*(.68+.34*envWind);\n'+
        'float fade=1.-smoothstep(.20,1.20,fwidth(w0));\n'+
        'diffuseColor.rgb=mix(diffuseColor.rgb,envSky,.22+.31*f)+vec3(.055,.045,.035)*sin(w0)*fade*(.16+.34*envWind);');
  };
  const liquid=new T.Mesh(g,material);
  liquid.receiveShadow=!!look?.shadows;
  root.add(liquid);
  mesh.rootY=row.level-.006;
  mesh.fiber=0;
  const base=color(p.leaf).lerp(color(p.bamboo),.18);
  const top=color(p.seed);
  for(const [x,z,h,turn,r] of row.plants){
    const c=base.clone().lerp(top,.15+r*.54);
    for(let j=0;j<5;j++){
      const a=turn*6.283+j*2.39996, u=Math.cos(a),v=Math.sin(a);
      const reach=h*(.24+.11*j);
      const W=(.048+(j%2)*.011)*h;
      const base=[x+u*h*.099,row.level-.012,z+v*h*.099];
      const middle=[x+u*reach*.61,row.level+h*(.57+.043*j),z+v*reach*.61];
      const tip=[x+u*reach,row.level+h*(.92-.106*(j%3)),z+v*reach];
      mesh.quad([base[0]-v*W,base[1],base[2]+u*W],[base[0]+v*W,base[1],base[2]-u*W],
          [middle[0]+v*W*.51,middle[1],middle[2]-u*W*.51],[middle[0]-v*W*.51,middle[1],middle[2]+u*W*.51],c);
      mesh.tri([middle[0]-v*W*.51,middle[1],middle[2]+u*W*.51],
          [middle[0]+v*W*.51,middle[1],middle[2]-u*W*.51],tip,c);
    }
  }
  return frame=>{
    clock.value=frame.time;
    wind.value=Math.max(Math.abs(frame.wind),frame.weather?.wind??0);
  };
}
