import * as T from './three.module.min.js';
import {color} from './world.js';

const NIGHT_FIRE = new T.Color('#f7a760');
const MAX_LIGHTS = 6;

// Concave authored plates are tessellated in their dominant plane. Vertex
// coordinates/UVs retained; the shared scene depth buffer determines visibility.
function triangles(pts) {
  if(pts.length===3) return [[0,1,2]];
  const normal=new T.Vector3();
  for(let j=0;j<pts.length;j++){
    const [a,b,c]=pts[j], [x,y,z]=pts[(j+1)%pts.length];
    normal.x+=(b-y)*(c+z); normal.y+=(c-z)*(a+x); normal.z+=(a-x)*(b+y);
  }
  const a=normal.toArray().map(Math.abs), axis=a.indexOf(Math.max(...a));
  const drop=pts.map(p=>new T.Vector2(...p.filter((_,i)=>i!==axis)));
  return T.ShapeUtils.triangulateShape(drop,[]);
}
function geometry(rows) {
  const points=[], tones=[], uvs=[], weaves=[], receivers=[];
  for(const [panel,fill,uv,receiver] of rows) {
    const vertex=Array.isArray(fill[0]); const rgb=vertex?fill.map(color):color(fill);
    for(const tri of triangles(panel)) for(const i of tri) {
      const c=vertex?rgb[i]:rgb; points.push(...panel[i]); tones.push(c.r,c.g,c.b);
      uvs.push(...(uv ? uv[i] : [0,0])); weaves.push(uv?1:0);receivers.push(receiver??0);
    }
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(points,3));
  g.setAttribute('color',new T.Float32BufferAttribute(tones,3));
  g.setAttribute('uv',new T.Float32BufferAttribute(uvs,2));
  g.setAttribute('woven',new T.Float32BufferAttribute(weaves,1));
  g.setAttribute('receiver',new T.Float32BufferAttribute(receivers,1));
  return g;
}
function material(lamps, soil, fabric, torch=null, terrain=false, windows=[]) {
  const mat=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide});
  const size=Math.min(lamps.length,MAX_LIGHTS);
  const slots=lamps.slice(0,MAX_LIGHTS);
  const count=windows.length;
  mat.customProgramCacheKey=()=>`metric:${size}:${!!soil}:${fabric}:${!!torch}:${terrain}:${count}`;
  mat.onBeforeCompile=s=>{
    const lights=slots.map(l=>new T.Vector4(...l.pos,l.radius));
    const planes=slots.map(l=>l.wall ? new T.Vector4(...l.normal,-new T.Vector3(...l.wall).dot(new T.Vector3(...l.normal))) :
                                       new T.Vector4(0,0,0,1));
    if(size) {
      s.uniforms.metricLight={value:lights};
      s.uniforms.metricWall={value:planes};
      s.uniforms.metricPower={value:slots.map(l=>l.intensity)};
      s.uniforms.metricAmber={value:NIGHT_FIRE};
    }
    if(count) {
      s.uniforms.winCenter={value:windows.map(w=>new T.Vector3(...w.center))};
      s.uniforms.winRay={value:windows.map(w=>new T.Vector3(...w.ray))};
      s.uniforms.winPlane={value:windows.map(w=>new T.Vector4(...w.inward,...w.axis))};
      s.uniforms.winBox={value:windows.map(w=>new T.Vector4(...w.half,w.power,w.softness))};
      s.uniforms.winOrigin={value:windows.map(w=>new T.Vector3(...w.origin))};
      s.uniforms.winExtents={value:windows.map(w=>new T.Vector3(...w.extents))};
      s.uniforms.winRight={value:windows.map(w=>new T.Vector2(...w.right))};
      s.uniforms.winTint={value:windows.map(w=>color(w.color))};
    }
    if(torch) {
      s.uniforms.torchHit={value:torch.hit};
      s.uniforms.torchMixer={value:torch.mix};
    }
    if(soil) s.uniforms.metricSoil={value:new T.Vector3(soil.scale??1,soil.seed??1,soil.contrast??.48)};
    s.vertexShader=`varying vec3 metricPoint;
      ${torch?'attribute float receiver; varying float wallReceiver;':''}
      ${fabric?'attribute float woven; varying float metricWoven; varying vec2 metricUv;':''}\n`+s.vertexShader
      .replace('#include <begin_vertex>', `#include <begin_vertex>
                  metricPoint=position;
                  ${torch?'wallReceiver=receiver;':''}
                  ${fabric?'metricWoven=woven;metricUv=uv;':''}`);
    s.fragmentShader=`varying vec3 metricPoint;
      ${torch?'varying float wallReceiver; uniform vec4 torchHit[2]; uniform vec2 torchMixer[2];':''}
      ${fabric?'varying float metricWoven; varying vec2 metricUv;':''}
      ${size?`uniform vec4 metricLight[${size}]; uniform vec4 metricWall[${size}];
        uniform float metricPower[${size}]; uniform vec3 metricAmber;`:''}
      ${soil?'uniform vec3 metricSoil;':''}
      ${count?`uniform vec3 winCenter[${count}],winRay[${count}],winOrigin[${count}],winExtents[${count}],winTint[${count}];
      uniform vec4 winPlane[${count}],winBox[${count}]; uniform vec2 winRight[${count}];`:''}

      \n`+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
        ${fabric?`if (metricWoven>.5) {
          vec2 panel=metricUv*2.;
          vec2 d=fwidth(panel);
          float coverage=1.-smoothstep(.045,.27,max(d.x,d.y));
          vec2 phase=fract(panel);
          float crossed=mod(floor(panel.x)+floor(panel.y),2.);
          float weave=mix(phase.x,phase.y,crossed);
          float ridge=(sin(weave*6.283185)*.047 + .028*smoothstep(.1,.3,weave) - .042*smoothstep(.81,.98,weave));
          diffuseColor.rgb*=1.+ridge*coverage;
        }`:''}
          ${count?`for(int i=0;i<${count};i++) {
          vec3 point=metricPoint-winOrigin[i];
          vec2 axis=winRight[i];
          vec3 local=vec3(dot(axis,point.xz),point.y,dot(vec2(-axis.y,axis.x),point.xz));
          vec3 extent=winExtents[i];
          // Clip to the actual room's inner faces, floor and ceiling. A
          // closed room does not borrow a rectangle from a screen overlay.
          if(abs(local.x)<extent.x+.004 && abs(local.z)<extent.z+.004 &&
             local.y>-.003 && local.y<extent.y+.004) {
            vec3 q=metricPoint-winCenter[i];
            float travel=dot(q.xz,winPlane[i].xy)/dot(winRay[i].xz,winPlane[i].xy);
            if(travel>.035) {
              vec3 hit=q-winRay[i]*travel;
              vec2 uv=abs(vec2(dot(hit.xz,winPlane[i].zw),hit.y));
              vec2 inside=1.-smoothstep(winBox[i].xy-vec2(winBox[i].w*.83),winBox[i].xy,uv);
              float gain=inside.x*inside.y*(.37*winBox[i].z)/(1.+travel*travel*.32);
              diffuseColor.rgb+=winTint[i]*gain;
            }
          }
        }`:''}
      ${soil?`vec2 field=metricPoint.xz/metricSoil.x;
          float seed=metricSoil.y*.7823;
          float shape=sin(field.x*.92+field.y*1.31+seed)*.34+cos(field.x*1.17-field.y*.77-seed)*.26;
          ${terrain?`float detail=sin(field.x*2.93 + cos(field.y*2.64-seed)*.74 + seed)*cos(field.y*2.45-field.x*.64)*.22;
          float softened=1.-smoothstep(.11,.46,max(fwidth(field.x),fwidth(field.y)));
          shape+=detail*softened;`:''}
          diffuseColor.rgb*=1.+shape*metricSoil.z*.28;`:''}
        ${torch?`for(int j=0;j<2;j++){
          if(torchMixer[j].y>0. && abs(wallReceiver-torchMixer[j].x)<.25) {
            float dist=length(metricPoint-torchHit[j].xyz)/torchHit[j].w;
            float beam=pow(max(0.,1.-dist*dist),1.42)*torchMixer[j].y;
            diffuseColor.rgb+=vec3(.40,.34,.21)*min(.78,beam);
          }
        }`:''}
        ${size?`for(int i=0;i<${size};i++){
          float wall=dot(vec4(metricPoint,1.),metricWall[i]);
          float a=max(0.,1.-distance(metricPoint,metricLight[i].xyz)/metricLight[i].w);
          diffuseColor.rgb+=metricAmber*(a*a*.32*metricPower[i]*step(-.001,wall));
        }`:''}
      `);
  };
  return mat;
}

const up=new T.Vector3(0,1,0);
function segments(group, specs) {
  const mats=new Map();
  for(const [points,tone,width] of specs) {
    const key=JSON.stringify(tone);
    if(!mats.has(key)) mats.set(key,new T.MeshBasicMaterial({color:color(tone)}));
    for (let i=1;i<points.length;i++) {
      const a=new T.Vector3(...points[i-1]), b=new T.Vector3(...points[i]), delta=b.clone().sub(a);
      if(delta.lengthSq()<1.e-9) continue;
      const m=new T.Mesh(new T.CylinderGeometry(width*.5,width*.5,delta.length(),6),mats.get(key));
      m.position.copy(a).lerp(b,.5);
      m.quaternion.setFromUnitVectors(up,delta.normalize());
      group.add(m);
    }
  }
}
function vergeMesh(rows) {
  const points=[], rgb=[];
  for(const [pt,shade,alpha] of rows) {
    const c=color(shade); points.push(...pt); rgb.push(c.r,c.g,c.b,alpha);
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(points,3));
  g.setAttribute('color',new T.Float32BufferAttribute(rgb,4));
  return new T.Mesh(g,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,transparent:true,depthWrite:false}));
}
// An ink mask on a real panel. Triangles/winding are explicit: the outer
// surface reads left to right and has no mirrored image on the back.
function signGeometry(panel,receiver) {
  const ids=[0,1,2,0,2,3], uv=[[0,1],[1,1],[1,0],[0,0]];
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(ids.flatMap(i=>panel[i]),3));
  g.setAttribute('uv',new T.Float32BufferAttribute(ids.flatMap(i=>uv[i]),2));
  g.setAttribute('color',new T.Float32BufferAttribute(new Array(18).fill(1),3));
  g.setAttribute('receiver',new T.Float32BufferAttribute(new Array(6).fill(receiver),1));
  return g;
}

function buildSigns(root, rows, lamps, torch, windows) {
  const panels=new Map();
  const loaded=Promise.all(rows.map(row=>{
    const texture=new T.Texture();
    texture.colorSpace=T.SRGBColorSpace;
    texture.minFilter=T.LinearMipmapLinearFilter;
    texture.magFilter=T.LinearFilter;
    texture.anisotropy=4;
    const mat=material(lamps,null,false,torch,false,windows);
    mat.map=texture;mat.side=T.FrontSide;
    mat.transparent=true;mat.depthWrite=false;mat.alphaTest=.012;
    const mesh=new T.Mesh(signGeometry(row.panel,row.receiver),mat);
    mesh.visible=false;
    mesh.userData.surfaceInk=true;
    panels.set(row.id,{mesh,receiver:row.receiver});
    root.add(mesh);
    return new Promise((resolve,reject)=>{
      const image=new Image();
      image.onload=()=>{
        texture.image=image;texture.needsUpdate=true;mesh.visible=true;resolve();
      };
      image.onerror=()=>reject(new Error('Invalid locally rasterized world sign: '+row.id));
      image.src='data:image/png;base64,'+row.map;
    });
  }));
  return async movement=>{
    await loaded;
    for(const row of movement){
      const {mesh,receiver}=panels.get(row.id);
      mesh.geometry.dispose();
      mesh.geometry=signGeometry(row.panel,receiver);
    }
  };
}
export function buildSurfaces(root,data) {
  const {surface,terrain,lines,lamps,nativeEarth,earthFaces,verges}=data.metric;
  const glowing=data.palette.night ? lamps : [];
  const torch={hit:[new T.Vector4(),new T.Vector4()],mix:[new T.Vector2(),new T.Vector2()]};
  const regular=material(glowing,null,true,torch,false,data.metric.windows), ground=material(glowing,nativeEarth?null:data.data.earth_material??null,false);
  const solid=new T.Mesh(geometry(surface),regular);
  root.add(solid);
  if(terrain.length) root.add(new T.Mesh(geometry(terrain),ground));
  if(nativeEarth) {
    const loam=material(glowing,data.data.earth_material,false,null,true);
    root.add(new T.Mesh(geometry(earthFaces),loam));
  }
  if(verges.length) root.add(vergeMesh(verges));
  if(data.data.earth_material && !nativeEarth) {
    const e=data.data.extent??75;
    root.add(new T.Mesh(geometry([[[[-e,-.003,-e],[e,-.003,-e],[e,-.003,e],[-e,-.003,e]],data.terrainColor]]),ground));
  }
  segments(root,lines);
  for(const l of glowing.slice(0,MAX_LIGHTS)) {
    if(!l.mount) {
      const bulb=new T.Mesh(new T.SphereGeometry(.039,12,8),
          new T.MeshBasicMaterial({color:0xfab573}));
      bulb.position.set(...l.pos); root.add(bulb);
    }
    // World-position lamp helps nearby scene accents read where it is
    // close; foliage and wood use their own matte, bounded practical response.
    const lamp=new T.PointLight(NIGHT_FIRE,l.intensity*.48,l.radius,1.65);
    lamp.position.set(...l.pos); root.add(lamp);
  }
  const moving=new T.Mesh(geometry([]),regular);
  root.add(moving);
  const detailed=new T.Group();
  root.add(detailed);
  const signs=buildSigns(root,data.metric.signs??[],glowing,torch,data.metric.windows);
  return async ({surface,lines,signs:movement},beams)=>{
    for(let j=0;j<2;j++){
      const b=beams[j];
      if(b){torch.hit[j].set(...b.target,b.radius);torch.mix[j].set(b.id,b.strength);}
      else torch.mix[j].set(0.,0.);
    }
    moving.geometry.dispose();
    moving.geometry=geometry(surface);
    const used=new Set();
    detailed.traverse(o=>{
      if(o.geometry) o.geometry.dispose();
      if(o.material) used.add(o.material);
    });
    detailed.clear();
    for(const m of used)m.dispose();
    segments(detailed,lines);
    await signs(movement??[]);
  };
}

// Only actual world-space streaks; opaque scenery keeps normal depth testing.
// Rain and bolt opacity are per-line and never affect the HUD or captions.
export function buildClimate(root, palette) {
  const vertices = [], alpha = [], colors=[];
  const raindrop = color(palette.night ? '#a9c5dc':'#dce5ed'), white=color('#d0dcf1');
  const initial=new T.BufferGeometry();
  initial.setAttribute('position',new T.Float32BufferAttribute([],3));
  const strokes=new T.LineSegments(initial,new T.ShaderMaterial({
    transparent:true,depthTest:true,depthWrite:false,vertexColors:true,
    vertexShader:`attribute float strength; varying float opacity0; varying vec3 tone;
      void main(){ opacity0=strength; tone=color; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader:`varying float opacity0; varying vec3 tone;
      void main(){ gl_FragColor=vec4(tone,opacity0);
      #include <colorspace_fragment>
      }`
  }));
  strokes.frustumCulled=false;
  strokes.renderOrder=2;
  strokes.visible=false;
  root.add(strokes);
  return state=>{
    strokes.visible=!!state && (state.rain.length>0 || state.bolt.length>0);
    if(!strokes.visible)return;
    vertices.length=0;alpha.length=0;colors.length=0;
    function add(a,b,v,n,c) {
      vertices.push(...a,...b);alpha.push(v,n);colors.push(c.r,c.g,c.b,c.r,c.g,c.b);
    }
    for(const [a,b,v] of state.rain)add(a,b,v,v*.18,raindrop);
    for(let i=1;i<state.bolt.length;i++) add(state.bolt[i-1],state.bolt[i],state.flash*.8,state.flash*.8,white);
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
    g.setAttribute('color',new T.Float32BufferAttribute(colors,3));
    g.setAttribute('strength',new T.Float32BufferAttribute(alpha,1));
    strokes.geometry.dispose();strokes.geometry=g;
  };
}
