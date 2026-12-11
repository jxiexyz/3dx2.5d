import * as T from './three.module.min.js';
import {buildWorld,color} from './world.js';
import {Actor,Apparition} from './actor.js';
import {buildWater} from './water.js';
import {buildDebris} from './debris.js';
import {walkingTorch} from './torch.js';
import {buildCrowd} from './crowd.js';
import {frameLook} from './environment.js';
import {buildSurfaces,buildClimate} from './surfaces.js';
import {LensFocus} from './focus.js';

const renderer=new T.WebGLRenderer({canvas:document.querySelector('canvas'),antialias:true});
renderer.setPixelRatio(1);
renderer.outputColorSpace=T.SRGBColorSpace;
renderer.autoClear=false;
let depthOfField;
const camera=new T.PerspectiveCamera();
const sky=new T.Scene(), skyCamera=new T.Camera();
const uniforms={horizon:{value:.48},heading:{value:0},cloud:{value:0},drift:{value:0},authoredHorizon:{value:0}};
for(const k of ['sky_top','sky_mid','sky_horizon','hill_far','hill_near','soil']) uniforms[k]={value:new T.Color()};
const skyMaterial=new T.ShaderMaterial({
  uniforms,depthTest:false,depthWrite:false,
  vertexShader:'varying vec2 uv0; void main(){uv0=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader:`varying vec2 uv0;
    uniform float horizon,heading,cloud,drift,authoredHorizon;
    uniform vec3 sky_top,sky_mid,sky_horizon,hill_far,hill_near,soil;
    void main(){
      float y=1.-uv0.y, stop=clamp(horizon,.28,.63), x=(uv0.x+heading*.32)*7.;
      vec3 sky=mix(sky_top,sky_mid,smoothstep(0.,.57*stop,y));
      sky=mix(sky,sky_horizon,smoothstep(.57*stop,stop,y));
      if(cloud>.0) {
        float n=.48+.18*sin(x*1.8+y*2.42+drift)+.16*sin(x*2.6-y*5.0-drift*.71);
        float l=dot(sky,vec3(.2126,.7152,.0722));
        sky=mix(sky,mix(vec3(l),sky,.45)*(.69+.31*n),cloud*.87);
      }
      for(int i=0;i<3;i++){
        float f=float(i);
        float line=horizon+.024*f-.026-(.047+.005*f)*(sin(x*.76+f*.81)*.61+sin(x*1.7+f*.5)*.19+sin(x*2.86-f)*.09);
        sky=mix(sky,mix(hill_far,hill_near,f*.43),smoothstep(line-.001,line+.001,y)*(1.-authoredHorizon));
      }
      gl_FragColor=vec4(mix(sky,soil,smoothstep(horizon+.042,horizon+.044,y)),1.);
      #include <colorspace_fragment>
    }`
});
sky.add(new T.Mesh(new T.PlaneGeometry(2,2),skyMaterial));
let environmentLook, actorHaze;
let scene, root, updateWorld, updateSurfaces, updateClimate, updateDebris, updateLook, cast, atmosphere, water, walkLight, crowd;
const actors=new Map(), ghostCast=new Map();

window.loadWorld=data => {
  if(water) water.dispose();
  if(walkLight) walkLight.dispose();
  if(scene) {
    const disposable=new Set();
    scene.traverse(o => {
      if(o.geometry) disposable.add(o.geometry);
      if(o.shadow?.map) disposable.add(o.shadow.map);
      if(o.material) {
        disposable.add(o.material);
        if(o.material.map) disposable.add(o.material.map);
        for(const u of Object.values(o.material.uniforms??{}))if(u.value?.isTexture)disposable.add(u.value);
      }
    });
    for(const item of disposable) item.dispose();
  }
  actors.clear();
  ghostCast.clear();
  scene=new T.Scene();
  root=new T.Group();
  // KitKampung looks down +Z. Reflect once at the scene boundary.
  root.scale.z=-1;
  scene.add(root);
  atmosphere=data.data.atmosphere ?? {};
  const mist=atmosphere.mist ?? 0.;
  const design=data.metric.environment?.materialDesign;
  actorHaze=color(data.palette.haze);
  scene.fog=new T.Fog(design?.haze?color(design.haze):actorHaze.clone(),13.-5.*mist,100.-42.*mist);
  const nightRoom=!!data.palette.night && data.metric.architecture;
  if(!data.metric.environment?.look){
  scene.add(new T.HemisphereLight(0xfff9ed,0xe9dcd5,nightRoom?1.78:2.9));
  const sun=new T.DirectionalLight(0xffedda,nightRoom?.38:1.0);
  sun.position.set(-5,9,4);
  scene.add(sun);
  }
  environmentLook=data.metric.environment?.look;
  updateLook=frameLook(data.metric.environment,data.palette,scene,root,renderer);
  uniforms.authoredHorizon.value=data.metric.environment?.look?.horizon==='authored'?1:0;
  for(const k of Object.keys(uniforms)) {
    if(k in data.palette) uniforms[k].value=color(data.palette[k]);
  }
  if(design?.haze) {
    uniforms.hill_far.value.lerp(color(design.haze),.48);
    uniforms.hill_near.value.lerp(color(design.haze),.26);
  }
  updateWorld=buildWorld(root,data);
  updateSurfaces=buildSurfaces(root,data);
  updateClimate=buildClimate(root,data.palette);
  updateDebris=buildDebris(root,data.metric.debris,data.palette);
  walkLight=data.walking ? walkingTorch(root) : null;
  crowd=buildCrowd(root,data.crowd,camera,scene.fog);
  water=buildWater(scene,data.metric.water);
  if(data.palette.night && atmosphere.moon_strength) {
    const yaw=T.MathUtils.degToRad(atmosphere.moon_yaw??12),
      elev=T.MathUtils.degToRad(atmosphere.moon_elevation??17), r=175;
    const moon=new T.Mesh(new T.SphereGeometry(1.35,18,10),
      new T.MeshBasicMaterial({color:new T.Color(0xe7dac2).multiplyScalar(.55+.45*atmosphere.moon_strength),fog:false}));
    moon.position.set(r*Math.sin(yaw)*Math.cos(elev),r*Math.sin(elev),r*Math.cos(yaw)*Math.cos(elev));
    root.add(moon);
  }
  cast=data.cast;
};

window.renderPicture=async frame => {
  const {w,h,eye,basis}=frame;
  if(renderer.domElement.width!==w || renderer.domElement.height!==h) renderer.setSize(w,h,false);
  camera.position.set(eye[0],eye[1],-eye[2]);
  camera.lookAt(eye[0]+basis[0],eye[1],-eye[2]-basis[1]);
  camera.fov=T.MathUtils.radToDeg(2*Math.atan(.5/frame.lens));
  camera.aspect=w/h;
  camera.near=frame.near;
  camera.far=2048;
  camera.updateProjectionMatrix();
  // The legacy lens shifts the principal point instead of pitching the camera.
  camera.projectionMatrix.elements[8]=1-2*frame.center;
  camera.projectionMatrix.elements[9]=2*frame.horizon-1;
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  uniforms.horizon.value=frame.horizon;
  uniforms.heading.value=basis[0];
  uniforms.cloud.value=frame.weather?.cloud ?? 0.;
  uniforms.drift.value=frame.weather ? frame.weather.phase + frame.time*.041 : 0.;
  updateLook(frame);
  frame.actorLook=environmentLook?{near:scene.fog.near,far:scene.fog.far,color:actorHaze,
      tint:(environmentLook.warmth??.46)*(1.-.55*(frame.weather?.cloud??0.))}:null;
  updateWorld(frame);
  updateClimate(frame.weather);
  updateDebris(frame.weather?.debris);
  if(water) water.update(frame);
  await updateSurfaces(frame.metric,frame.flashlight);
  for(const actor of actors.values()) actor.group.visible=false;
  for(const ghost of ghostCast.values()) ghost.sprite.visible=false;
  for(const sample of frame.apparitions) {
    if(!ghostCast.has(sample.id))ghostCast.set(sample.id,new Apparition(root));
    await ghostCast.get(sample.id).update(sample);
  }
  for(const sample of frame.actors) {
    if(!actors.has(sample.id)) actors.set(sample.id,new Actor(root,camera));
    const actor=actors.get(sample.id);
    actor.group.visible=true;
    await actor.update(sample,frame);
  }
  await crowd.update(frame.crowd,basis);
  if(walkLight) walkLight.draw(renderer,scene,frame.walkLight);
  if(frame.focusDepth && frame.focusDepth.strength>0){
    depthOfField ??= new LensFocus(renderer);
    depthOfField.draw(sky,skyCamera,scene,camera,frame,[...ghostCast.values()]);
  } else {
    renderer.clear();
    renderer.render(sky,skyCamera);
    renderer.render(scene,camera);
  }
  // Read synchronously in the draw task, before the browser discards the buffer.
  return renderer.domElement.toDataURL('image/png').split(',')[1];
};
