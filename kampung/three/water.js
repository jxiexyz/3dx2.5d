import * as T from './three.module.min.js';
import { Reflector } from './Reflector.js';
import {color} from './world.js';

// The render target contains this same 3-D location reflected about the one
// authored water plane. Surface polygons delimit wet pixels, not a screen mask.
const SHADER={
  name:'KampungWater',
  uniforms:{
    'tDiffuse':{value:null},'color':{value:null},'textureMatrix':{value:null},
    'clock':{value:0},'ripple':{value:0},'flow':{value:0},'reflectance':{value:0},
    'weatherWind':{value:0},'seed':{value:0},'axis':{value:new T.Vector2(0,1)},
    'crossAxis':{value:new T.Vector2(1,0)},'distant':{value:new T.Color()}
  },
  vertexShader:`
    uniform mat4 textureMatrix;
    varying vec4 mirrorUv;
    varying vec2 xz;
    varying vec3 worldPoint;
    void main(){
      xz=position.xy;
      worldPoint=(modelMatrix*vec4(position,1.)).xyz;
      mirrorUv=textureMatrix*vec4(position,1.);
      gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
    }`,
  fragmentShader:`
    uniform sampler2D tDiffuse;
    uniform vec3 color,distant;
    uniform float clock,ripple,flow,reflectance,weatherWind,seed;
    uniform vec2 axis,crossAxis;
    varying vec4 mirrorUv;
    varying vec2 xz;
    varying vec3 worldPoint;
    void main(){
      float along=dot(xz,axis)-clock*flow;
      float bank=dot(xz,crossAxis);
      float noise=sin(along*2.49+sin(bank*2.61+seed)+clock*.31);
      float glint=sin(along*5.7+bank*1.12+seed*.51-clock*.47);
      float distanceView=distance(cameraPosition,worldPoint);
      float strength=ripple*max(.45,1.-distanceView*.016)*(1.+weatherWind*.45);
      float fresnel=clamp(1.-abs(cameraPosition.y-worldPoint.y)/max(.01,distanceView),0.,1.);
      vec2 uv=mirrorUv.xy/max(.0001,mirrorUv.w);
      uv+=vec2(noise*.0016,glint*.0011)*strength;
      vec3 reflection=reflectance>0. ? texture2D(tDiffuse,clamp(uv,.002,.998)).rgb : distant;
      vec3 body=mix(color,distant,clamp(.06+distanceView*.004,0.,.35));
      vec3 outColor=mix(body,reflection,reflectance*(.29+.71*fresnel));
      float fine=1.-smoothstep(.23,1.2,fwidth(along*5.7+bank*1.12));
      outColor+=vec3(.078,.094,.099)*(noise*.22+glint*.34*fine)*strength;
      gl_FragColor=vec4(max(vec3(0.),outColor),1.);
      #include <colorspace_fragment>
    }`
};

export function buildWater(scene,spec){
  if(!spec)return null;
  const vertices=[];
  for(const patch of spec.patches){
    const contour=patch.map(p=>new T.Vector2(...p));
    for(const triangle of T.ShapeUtils.triangulateShape(contour,[]))
      for(const i of triangle) vertices.push(...patch[i],0.);
  }
  const geom=new T.BufferGeometry();
  geom.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
  // Place outside the source root's reflected Z so the reflector normal points
  // up in world space. Positive local Y still maps exactly to source +Z.
  const plane=new Reflector(geom,{
      shader:SHADER,color:color(spec.tone),textureWidth:384,textureHeight:682,
      clipBias:.001,multisample:0
  });
  plane.rotation.x=-Math.PI/2;
  plane.position.y=spec.level;
  const u=plane.material.uniforms;
  u.ripple.value=spec.ripple;
  u.flow.value=spec.flow;
  u.reflectance.value=spec.reflection;
  u.seed.value=spec.seed;
  u.axis.value.set(...spec.axis);
  u.crossAxis.value.set(...spec.mid);
  u.distant.value.copy(color(spec.sky));
  const capture=plane.onBeforeRender;
  plane.onBeforeRender=function(renderer,world,camera,...rest){
    if(spec.reflection<=0)return;
    const background=world.background;
    // The visible sky is a separate plate. Give only the mirror camera a
    // matching distant sky fill while it traces actual scene geometry.
    world.background=u.distant.value;
    try{capture.call(this,renderer,world,camera,...rest);}
    finally{world.background=background;}
  };
  scene.add(plane);
  return {
    update(frame){u.clock.value=frame.time;u.weatherWind.value=frame.weather?.wind??0.;},
    dispose(){scene.remove(plane);plane.dispose();plane.geometry.dispose();}
  };
}
