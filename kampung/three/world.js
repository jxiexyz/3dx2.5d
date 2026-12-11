import * as T from './three.module.min.js';
import {grove,terrace} from './environment.js';

export function color(value) {
  return Array.isArray(value) ? new T.Color().setRGB(...value.map(v => v / 255), T.SRGBColorSpace) : new T.Color(value);
}

// Static scenery shares one vertex buffer. Each triangle keeps its painted tone.
class Landscape {
  constructor() {
    this.vertices = [];
    this.colors = [];
    this.plantBase = [];
    this.oldHeight = [];
    this.rootY = 0.;
    this.fiber = 0.;
  }
  tri(a, b, c, fill) {
    const rgb = color(fill);
    for (const point of [a,b,c]) {
      this.vertices.push(...point);
      this.colors.push(rgb.r, rgb.g, rgb.b);
      this.plantBase.push(this.rootY);
      this.oldHeight.push(this.fiber);
    }
  }
  quad(a,b,c,d,fill) {
    this.tri(a,b,c,fill);
    this.tri(a,c,d,fill);
  }
  ground(points, y, fill) {
    const contour = points.map(([x,z]) => new T.Vector2(x,z));
    for (const face of T.ShapeUtils.triangulateShape(contour, [])) {
      this.tri(...face.map(i => [points[i][0], y, points[i][1]]), fill);
    }
  }
  box(x,y,z,w,h,d,fill) {
    const a=x-w/2, b=x+w/2, l=z-d/2, r=z+d/2, t=y+h;
    const side=color(fill).multiplyScalar(.82);
    this.quad([a,y,l],[b,y,l],[b,t,l],[a,t,l],fill);
    this.quad([a,y,r],[b,y,r],[b,t,r],[a,t,r],side);
    this.quad([a,y,l],[a,y,r],[a,t,r],[a,t,l],side);
    this.quad([b,y,l],[b,y,r],[b,t,r],[b,t,l],side);
    this.quad([a,t,l],[b,t,l],[b,t,r],[a,t,r],fill);
  }
  finish(look, shadow=true) {
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(this.vertices,3));
    g.setAttribute('color', new T.Float32BufferAttribute(this.colors,3));
    g.setAttribute('plantBase', new T.Float32BufferAttribute(this.plantBase,1));
    g.setAttribute('oldHeight', new T.Float32BufferAttribute(this.oldHeight,1));
    if(look)g.computeVertexNormals();
    const M=look?T.MeshLambertMaterial:T.MeshBasicMaterial;
    const out=new T.Mesh(g,new M({vertexColors:true,side:T.DoubleSide}));
    out.castShadow=!!look?.shadows&&shadow;
    out.receiveShadow=!!look?.shadows;
    return out;
  }
}

function path(mesh, route, dust, p) {
  const y=route.rise ?? .04, top=route.color ?? p.bund;
  let previous;
  route.points.forEach(([x,z], i, points) => {
    const a=points[Math.max(0,i-1)], b=points[Math.min(points.length-1,i+1)];
    const dx=b[0]-a[0], dz=b[1]-a[1], k=route.width/(2*(Math.hypot(dx,dz)||1));
    const pair=[-1,1].map(sign => [x+sign*k*dz,y,z-sign*k*dx]);
    if (previous) {
      mesh.quad(...previous,pair[1],pair[0],top);
      for(let j=0;j<2;j++) {
        const a=previous[j], b=pair[j];
        mesh.quad(a,b,[b[0],0,b[2]],[a[0],0,a[2]],p.bund_edge);
      }
    }
    previous=pair;
  });
  const shade=color(top).lerp(color(p.bund_edge),.14);
  for (const [x,z,r] of dust) {
    mesh.tri([x-r,y+.002,z],[x+r,y+.002,z+.01],[x,y+.002,z+.034],shade);
  }
}

function house(mesh, o, p) {
  const [x,z]=o.at, [w,d,h]=o.dimensions ?? [3.5,2.6,2.45];
  const base=o.rise ?? .15, e=base+h, peak=e+w*.27;
  mesh.box(x,base,z,w,h,d,o.wall ?? p.wall);
  const a=z-d/2-.30, b=z+d/2+.30, roof=o.roof ?? p.roof;
  for(const sign of [-1,1]) {
    const edge=x+sign*(w/2+.3);
    mesh.quad([edge,e-.12,a],[x,peak,a],[x,peak,b],[edge,e-.12,b],
              color(roof).multiplyScalar(sign>0?.83:1));
    const gable=z+sign*d/2;
    mesh.tri([x-w/2,e,gable],[x+w/2,e,gable],[x,peak,gable],o.wall ?? p.wall);
    for(const [at,low,high,span] of [[.14,.83,1.44,.14],[.52,0,1.82,.21],[.77,.85,1.47,.13]]) {
      const left=x+w*(at-.5), front=gable+sign*.012;
      mesh.quad([left,base+low,front],[left+w*span,base+low,front],
                [left+w*span,base+high,front],[left,base+high,front],p.trim);
    }
  }
}

function plant(mesh, o, canopy, p, rootY) {
  mesh.rootY=rootY;
  const [x,z]=o.at, [stems,clusters,leaves]=canopy;
  const stem=o.stem_color ?? p.bamboo, leaf=o.leaf_color ?? p.leaf;
  const width=o.kind==='tree'?.08:.028;
  for (const [a,b,h,offset] of stems) {
    mesh.quad([x+a-width,rootY,z+offset],[x+a+width,rootY,z+offset],
              [x+b+width*.45,rootY+h,z+offset],[x+b-width*.45,rootY+h,z+offset],stem);
    mesh.quad([x+a,rootY,z+offset-width],[x+a,rootY,z+offset+width],
              [x+b,rootY+h,z+offset+width*.45],[x+b,rootY+h,z+offset-width*.45],p.bamboo_lit);
  }
  for (const [ox,y,oz,span,type,shade] of clusters) {
    const tone=color(leaf).lerp(color(p.bamboo_lit),shade*.32);
    for (const [u,v,len,theta,thick] of leaves[type]) {
      const cx=x+ox+u*span, cy=rootY+y+v*span, cz=z+oz+v*span;
      const dx=Math.cos(theta)*len*span, dy=Math.sin(theta)*len*span;
      const r=thick*span*(o.kind==='tree'?.5:.34);
      mesh.quad([cx-dx*.4,cy-dy*.4,cz],[cx,cy+r,cz-r*.5],
                [cx+dx,cy+dy,cz+dx*.45],[cx,cy-r,cz+r*.5],tone);
    }
  }
}

export function buildWorld(root, data) {
  const {palette:p, fields, canopies, dust}=data, w=data.data;
  const mesh=new Landscape(), foliage=new Landscape(), bells=new Map();
  const look=data.metric.environment?.look;
  const e=w.extent ?? 75;
  if(!w.earth_material) mesh.ground([[-e,-e],[e,-e],[e,e],[-e,e]],data.metric.water?-.002:0,p.soil);
  for(const [f,rows] of fields) {
    const [[a,b],[c,d]]=f.bounds;
    mesh.ground([[a,b],[c,b],[c,d],[a,d]],.009,f.water ?? p.paddy);
    for(let i=1;i<15;i++) {
      const z=b+(d-b)*i/16, l=a+(c-a)*(.035+.04*(i%3)), r=c-(c-a)*(.022+.032*(i%5));
      mesh.ground([[l,z],[r,z],[r,z+.05],[l,z+.05]],.012,color(p.paddy).lerp(color(p.paddy_shine),.24));
    }
    for (const [x,z,h,spread,v] of rows) {
      const ink=color(p.seed).lerp(color(p.bund_edge),v*.45);
      for(const s of [-.34,-.13,.17,.33]) {
        foliage.tri([x-.013,.013,z],[x+.013,.013,z+.01],[x+s*spread*h,h*(1-Math.abs(s)*.4),z+s*h*.52],ink);
      }
    }
  }
  for(const patch of w.ground ?? []) mesh.ground(patch.points,patch.height ?? .012,patch.color ?? p.dry);
  if(!data.metric.metricPath) for(const route of w.paths ?? []) {
    if(!route.paving && !route.worn) path(mesh,route,dust[route.id],p);
  }
  for(const o of w.objects ?? []) {
    const [x,z]=o.at, h=o.height ?? 1.92;
    if(o.kind==='house') house(mesh,o,p);
    if((o.kind==='tree' || o.kind==='bamboo') && !o.old_growth) plant(foliage,o,canopies[o.id],p,data.metric.plantBase[o.id]??0.);
    if(o.kind==='marker') {
      const span=o.span ?? 1.2;
      mesh.box(x,0,z,.081,h,.081,o.color ?? p.trim);
      mesh.box(x+span*.22,h*.94-.06,z,span,.12,.065,o.color ?? p.trim);
    }
    if(o.kind==='bell') {
      mesh.box(x,0,z,.102,h+.11,.1,o.wood ?? p.trim);
      mesh.box(x+.22,h-.07,z,.64,.09,.1,o.wood ?? p.trim);
      mesh.quad([x+.042,h-.27,z],[x+.118,h-.28,z],[x+.12,h-.62,z],[x+.044,h-.59,z],o.ribbon ?? '#667c80');
      const hanger=new T.Group();
      hanger.position.set(x+.39,h-.073,z);
      const shape=new T.Mesh(new T.CylinderGeometry(.064,.112,.16,14),
        new T.MeshLambertMaterial({color:color(o.color ?? '#a17654')}));
      shape.position.y=-.36;
      const cord=new T.Mesh(new T.CylinderGeometry(.008,.008,.30,6),new T.MeshBasicMaterial({color:color(p.ink)}));
      cord.position.y=-.15;
      const clapper=new T.Mesh(new T.SphereGeometry(.026,8,6),new T.MeshLambertMaterial({color:0xb38780}));
      clapper.position.y=-.452;
      hanger.add(shape,cord,clapper);
      root.add(hanger);
      bells.set(o.id,hanger);
    }
  }
  for(const [[x,y,z], h,k,tone] of data.metric.tufts) {
    foliage.rootY=y;
    for(const s of [-.76,-.29,.25,.66]) {
      const u=x+s*h*.39, v=z+k*s*h*.31;
      foliage.tri([u-h*.104,y,v],[u+h*.098,y,v],[u+s*h*.54,y+h*.84,v+k*h*.25],tone);
    }
  }
  for(const [p,tone,y] of data.metric.grassBlades) {
    foliage.rootY=y;
    if(p.length===3) foliage.tri(...p,tone);
    else foliage.quad(...p,tone);
  }
  for(const [face,tone,root,flexHeight] of data.metric.oldTrees) {
    foliage.rootY=root;
    foliage.fiber=flexHeight;
    for(let n=1;n<face.length-1;n++) foliage.tri(face[0],face[n],face[n+1],tone);
  }
  const live=new Landscape();
  for(const g of data.metric.environment?.growth??[])grove(foliage,g,p);
  const fieldCycles=(data.metric.environment?.paddies??[]).map(row=>terrace(live,root,row,p,look));
  root.add(mesh.finish(look));
  const growth=foliage.finish(look);
  const plants=live.finish(look,false);
  // A rooted bend in metres, driven by the episode clock and shot wind.
  // Keep the last term's harmonic/phase in sync with three_wind.tree_gust.
  const gust={value:0}, time={value:0}, storm={value:0}, heading={value:new T.Vector2(1,0)}, phase={value:0};
  const sway = shader => {
    shader.uniforms.wind=gust; shader.uniforms.clock=time;
    shader.uniforms.storm=storm; shader.uniforms.windHeading=heading; shader.uniforms.phase=phase;
    shader.vertexShader='uniform float wind; uniform float clock; uniform float storm; uniform vec2 windHeading; uniform float phase; attribute float plantBase; attribute float oldHeight;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nfloat liftRoot=max(0.,position.y-plantBase);\n      float wooden=oldHeight<0.?0.:(oldHeight>0.?pow(clamp(liftRoot/oldHeight,0.,1.),1.6)*.86:1.);\n      transformed.x += wooden * liftRoot * wind * .055 * (.55 + .45*sin(clock*1.14+position.z*.8));\n      transformed.xz += wooden * liftRoot * storm * .20 * windHeading * (.54+.34*sin(clock*.94-dot(position.xz,windHeading)*.145+phase)+.10*sin(clock*2.1+phase));');
  };
  growth.material.onBeforeCompile=sway;
  plants.material.onBeforeCompile=sway;
  root.add(growth,plants);
  return frame => {
    for(const update of fieldCycles)update(frame);
    gust.value=frame.wind; time.value=frame.time;
    storm.value=frame.weather?.wind ?? 0.;
    phase.value=frame.weather?.phase ?? 0.;
    if(frame.weather)heading.value.set(...frame.weather.direction);
    for(const [id,[tx,ty]] of Object.entries(frame.bells)) {
      const obj=bells.get(id);
      obj.rotation.z=Math.atan2(tx-obj.position.x,obj.position.y-ty);
    }
  };
}
