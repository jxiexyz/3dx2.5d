import * as T from './three.module.min.js';

// Scene colour stays linear during the aperture gather. A real hardware depth
// texture contains the screen-visible opaque mesh or articulated actor pixel.
// The camera has a shifted principal point, not a pitched world; depth decode
// therefore matches Camera.depth, not Euclidean world distance.
const vertex=`
  varying vec2 uv0;
  void main(){uv0=uv;gl_Position=vec4(position.xy,0.,1.);}
`;
const fragment=`
  uniform sampler2D image,depthMap;
  uniform vec2 pixel, clipZ;
  uniform float focus,band,cap,gain,look;
  uniform int taps;
  varying vec2 uv0;
  float depthAt(vec2 p){
    float d=texture2D(depthMap,p).r;
    return clipZ.x*clipZ.y/(clipZ.y-d*(clipZ.y-clipZ.x));
  }
  // Signed circle of confusion: minus is in front of the sharp band.
  float coc(float z){
    float lo=max(.25,focus-band*.5);
    float hi=max(lo+.001,focus+band*.5);
    float v=1./max(.22,z);
    float side=z<lo ? -(v-1./lo) : max(1./hi-v,0.);
    return clamp(gain*side,-cap,cap);
  }
  void main(){
    vec2 uv=uv0;
    vec3 original=texture2D(image,uv).rgb;
    float base=depthAt(uv), blur=coc(base), radius=abs(blur);
    if(radius<.45){
      gl_FragColor=vec4(original,1.);
      #include <colorspace_fragment>
      return;
    }
    vec3 sum=original*1.8;
    float mass=1.8;
    for(int i=0;i<24;i++){
      if(i>=taps)break;
      float j=float(i);
      float theta=j*2.39996323;
      float r=sqrt((j+.65)/float(taps));
      vec2 q=clamp(uv+vec2(cos(theta),sin(theta))*r*radius*pixel,pixel*.5,1.-pixel*.5);
      float z=depthAt(q), other=coc(z);
      // Don't pull a sharply focused silhouette into a distant background.
      // Keep an opaque foreground edge as an occluder, except for a restrained
      // taper on the softer side of an ordinary shallow depth discontinuity.
      float layer=abs(blur-other);
      float similarity=1.-smoothstep(max(1.,radius*.20),max(2.1,radius*.82),layer);
      float perimeter=smoothstep(.05,.60,min(abs(other),radius));
      float w=(1.-.30*r*r)*similarity*perimeter;
      if(blur*other<0. || (z<base*.85 && other<blur-radius*.60))w=0.;
      vec3 sampleRgb=texture2D(image,q).rgb;
      // Deliberately restrained specular bias of existing highlights. No
      // synthetic points, clipped glow, per-frame random samples, or bloom.
      w*=1.+look*smoothstep(.48,.92,dot(sampleRgb,vec3(.2126,.7152,.0722)));
      sum+=sampleRgb*w;mass+=w;
    }
    gl_FragColor=vec4(mix(original,sum/mass,smoothstep(.45,1.45,radius)),1.);
    #include <colorspace_fragment>
  }
`;

const LAYER=7;
export class LensFocus {
  constructor(renderer) {
    this.renderer=renderer;
    this.camera=new T.Camera();
    this.scene=new T.Scene();
    const uniforms={
      image:{value:null},depthMap:{value:null},pixel:{value:new T.Vector2()},
      clipZ:{value:new T.Vector2()},focus:{value:1},band:{value:1},
      cap:{value:0},gain:{value:0},look:{value:0},taps:{value:24}
    };
    this.uniforms=uniforms;
    const mesh=new T.Mesh(new T.PlaneGeometry(2,2),
      new T.ShaderMaterial({uniforms,vertexShader:vertex,fragmentShader:fragment,
        depthTest:false,depthWrite:false,toneMapped:false}));
    mesh.frustumCulled=false;this.scene.add(mesh);
  }
  buffers(w,h) {
    if(this.target?.width===w && this.target?.height===h)return;
    if(this.target)this.target.dispose();
    const r=this.renderer, gl=r.getContext();
    let type=T.UnsignedByteType,fmt=gl.RGBA8;
    if(gl.getExtension('EXT_color_buffer_float')){
      type=T.HalfFloatType;fmt=gl.RGBA16F;
    }
    const choices=gl.getInternalformatParameter(gl.RENDERBUFFER,fmt,gl.SAMPLES);
    const samples=Array.from(choices).filter(x=>x<=4)[0]??0;
    this.target=new T.WebGLRenderTarget(w,h,{type,samples,depthBuffer:true,
      depthTexture:new T.DepthTexture(w,h),resolveDepthBuffer:true,
      minFilter:T.NearestFilter,magFilter:T.NearestFilter});
  }
  draw(sky,skyCamera,scene,camera,frame,ghosts) {
    const r=this.renderer,f=frame.focusDepth,u=this.uniforms;
    this.buffers(frame.w, frame.h);
    r.setRenderTarget(this.target);
    r.clear();
    r.render(sky,skyCamera);
    r.render(scene,camera);
    // Fading/fragment ghosts are blended ink, not an opaque depth plane.
    // Fully exposed sprite pixels add depth (alpha >= .76) after colour,
    // without altering their occlusion or the order of the normal colour pass.
    const stamps=ghosts.filter(g=>g.sprite.visible && g.opaqueDepth);
    if(stamps.length){
      const mask=camera.layers.mask;
      for(const g of stamps){
        const s=g.sprite,m=s.material;
        s.layers.enable(LAYER);m.colorWrite=false;m.depthWrite=true;m.alphaTest=.76;
      }
      try{
        camera.layers.set(LAYER);
        r.render(scene,camera);
      } finally {
        camera.layers.mask=mask;
        for(const g of stamps){
          const s=g.sprite,m=s.material;
          s.layers.disable(LAYER);m.colorWrite=true;m.depthWrite=false;m.alphaTest=.018;
        }
      }
    }
    r.setRenderTarget(null);
    u.image.value=this.target.texture;u.depthMap.value=this.target.depthTexture;
    u.pixel.value.set(1/frame.w,1/frame.h);
    u.clipZ.value.set(camera.near,camera.far);
    u.focus.value=f.focus;u.band.value=f.band;u.cap.value=f.radius*frame.h/1920;
    u.gain.value=82.*frame.h/1920*f.strength*(2.8/f.aperture)*
      T.MathUtils.clamp(frame.lens/.85,.6,1.85);
    u.look.value=f.bokeh;
    u.taps.value=f.quality==='preview'?12:24;
    r.clear();
    r.render(this.scene,this.camera);
  }
}
