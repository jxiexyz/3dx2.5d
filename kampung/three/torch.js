import * as T from './three.module.min.js';

// Opaque animated environment is rendered from the real lens to obtain
// visibility. The extra pass is small, local, and only exists in an opt-in walk.
const SIZE=448;
const BEAM_LAYER=3;
const zAxis=new T.Vector3(0,0,1);
function projection(material,beam) {
  const before=material.onBeforeCompile;
  const baseKey=material.customProgramCacheKey();
  material.customProgramCacheKey=()=>baseKey+':walkTorch:1';
  material.onBeforeCompile=shader=>{
    before(shader);
    Object.assign(shader.uniforms,beam);
    shader.vertexShader='varying vec3 lanternWorld;\n'+shader.vertexShader.replace(
      '#include <project_vertex>','#include <project_vertex>\n lanternWorld=(modelMatrix*vec4(transformed,1.)).xyz;');
    shader.fragmentShader=`varying vec3 lanternWorld;
      uniform sampler2D lanternDepth;
      uniform mat4 lanternVP;
      uniform vec3 lanternOrigin;
      uniform vec2 lanternReach;
      float lanternCover(vec2 uv,float depth) {
        float sampleDepth=texture2D(lanternDepth,uv).x;
        return smoothstep(depth-.00072,depth-.00038,sampleDepth);
      }
      `+shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      if(lanternReach.y>.001) {
        vec4 proj=lanternVP*vec4(lanternWorld,1.);
        if(proj.w>.09 && proj.w<lanternReach.x) {
          vec3 ndc=proj.xyz/proj.w;
          float circle=length(ndc.xy);
          if(circle<1. && abs(ndc.z)<1.) {
            vec2 uv=ndc.xy*.5+.5;
            float depth=ndc.z*.5+.5, bleed=0.;
            for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
              bleed+=lanternCover(uv+vec2(float(x),float(y))*.00305,depth);
            }
            vec3 normal=cross(dFdx(lanternWorld),dFdy(lanternWorld));
            float diffuse=max(.12,abs(dot(normalize(normal+vec3(1.e-6)),normalize(lanternOrigin-lanternWorld))));
            float distanceFade=1.-smoothstep(lanternReach.x*.42,lanternReach.x,proj.w);
            float edge=(1.-smoothstep(.20,1.,circle))*.78+(1.-smoothstep(.03,.52,circle))*.22;
            float gain=lanternReach.y*distanceFade*edge*(bleed/9.)*(.67+.33*diffuse)/(1.+proj.w*.084);
            diffuseColor.rgb+=vec3(.63,.56,.38)*gain*(.42+.58*sqrt(clamp(diffuseColor.rgb,0.,1.)));
          }
        }
      }`);
  };
  material.needsUpdate=true;
}
function sleeve(root) {
  const grip=new T.Group();
  const shell=new T.MeshStandardMaterial({color:'#424a47',roughness:.87});
  const tread=new T.MeshStandardMaterial({color:'#282e2d',roughness:1});
  const rim=new T.MeshStandardMaterial({color:'#677571',roughness:.76});
  const glass=new T.MeshBasicMaterial({color:'#ebc58d'});
  function segment(a,b,tip,len,at,mat) {
    const m=new T.Mesh(new T.CylinderGeometry(a,b,len,12),mat);
    m.rotation.x=Math.PI/2;
    m.position.z=at;
    grip.add(m);
  }
  segment(.029,.028,0,.142,-.022,shell);
  segment(.030,.030,0,.029,-.088,tread);
  for(let i=0;i<4;i++)segment(.0303,.0303,0,.005,-.055+i*.017,tread);
  segment(.039,.028,0,.044,.071,shell);
  segment(.041,.039,0,.024,.104,rim);
  segment(.031,.031,0,.002,.117,glass);
  root.add(grip);
  grip.visible=false;
  return {grip,shell};
}

export function walkingTorch(root){
  const shadow=new T.WebGLRenderTarget(SIZE,SIZE,{minFilter:T.NearestFilter,magFilter:T.NearestFilter,
                       depthBuffer:true,stencilBuffer:false,mipmaps:false});
  shadow.depthTexture=new T.DepthTexture(SIZE,SIZE,T.UnsignedIntType);
  const clear=new T.DataTexture(new Uint8Array([255,255,255,255]),1,1);
  clear.needsUpdate=true;
  const lens=new T.PerspectiveCamera(30,1,.085,12);
  lens.layers.set(BEAM_LAYER);
  const beam={
    lanternDepth:{value:clear},lanternVP:{value:new T.Matrix4()},
    lanternOrigin:{value:new T.Vector3()},lanternReach:{value:new T.Vector2(12,0)}
  };
  const done=new Set();
  // Only the actual opaque world, not the held prop, sky, water reflection or
  // a screen compositor. The moving cabin leaf retains its material and layer.
  root.traverse(o=>{
    if(!o.isMesh || !o.material?.isMeshBasicMaterial)return;
    // Ink receives the same beam as its wall but does not cast a second
    // rectangular shadow over the actual wall in the lens depth pass.
    if(o.material.transparent && !o.userData.surfaceInk)return;
    if(!o.userData.surfaceInk)o.layers.enable(BEAM_LAYER);
    if(!done.has(o.material)){
      projection(o.material,beam);
      done.add(o.material);
    }
  });
  const shell=sleeve(root);
  const vector=new T.Vector3();
  return {
    draw(renderer,scene,row) {
      shell.grip.visible=!!row;
      beam.lanternReach.value.y=0.;
      if(!row)return;
      shell.grip.position.set(...row.body);
      shell.grip.quaternion.setFromUnitVectors(zAxis,vector.set(...row.axis).normalize());
      shell.shell.color.set(row.color);
      if(row.power<=.001)return;
      lens.position.set(row.origin[0],row.origin[1],-row.origin[2]);
      lens.lookAt(lens.position.x+row.axis[0],lens.position.y+row.axis[1],lens.position.z-row.axis[2]);
      lens.fov=row.angle*2.;
      lens.far=row.reach; lens.updateProjectionMatrix(); lens.updateMatrixWorld(true);
      beam.lanternOrigin.value.copy(lens.position);
      beam.lanternVP.value.multiplyMatrices(lens.projectionMatrix,lens.matrixWorldInverse);
      beam.lanternDepth.value=clear;
      const current=renderer.getRenderTarget();
      renderer.setRenderTarget(shadow);
      renderer.clear();
      renderer.render(scene,lens);
      renderer.setRenderTarget(current);
      beam.lanternDepth.value=shadow.depthTexture;
      beam.lanternReach.value.set(row.reach,row.power);
    },
    dispose(){shadow.dispose();clear.dispose();}
  };
}
