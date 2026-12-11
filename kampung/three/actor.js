import * as T from './three.module.min.js';

function inkTexture(srgb=false) {
  const texture=new T.Texture();
  texture.minFilter=texture.magFilter=T.NearestFilter;
  texture.generateMipmaps=false;
  if(srgb)texture.colorSpace=T.SRGBColorSpace;
  return texture;
}

async function load(texture, raw){
  const im=new Image();
  im.src='data:image/png;base64,'+raw;
  await im.decode();
  texture.image=im;
  texture.needsUpdate=true;
}

// The quad only gives a projected fragment address. Visibility is determined
// by a different physical view depth for each articulated ink fragment. Neither
// the camera distance nor a single billboard plane sets the person's depth.
export class Actor {
  constructor(root,portraitCamera) {
    const ink=inkTexture(true), depth=inkTexture();
    const uniforms={
      ink:{value:ink}, artDepth:{value:depth},
      box:{value:new T.Vector4()}, limits:{value:new T.Vector2()},
      activeView:{value:1}, clipping:{value:new T.Vector2(.19,2048)},
      outdoorFog:{value:new T.Vector3(13,100,0)}, outdoorAir:{value:new T.Color()}, outdoorTint:{value:0}
    };
    this.quad=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
      uniforms, side:T.DoubleSide,forceSinglePass:true, depthTest:true,depthWrite:true,transparent:true,
      vertexShader:`uniform vec4 box; varying vec2 imageUv;
      void main(){imageUv=uv;gl_Position=vec4(mix(box.xy,box.zw,uv),0.,1.);}`,
      fragmentShader:`
        uniform sampler2D ink,artDepth; uniform vec2 limits; uniform float activeView;
        uniform vec2 clipping;
        uniform vec3 outdoorFog, outdoorAir;
        uniform float outdoorTint;
        varying vec2 imageUv;
        void main(){
          if(activeView<.5)discard;
          vec4 pixel=texture2D(ink,imageUv);
          if(pixel.a<.019)discard;
          vec2 bits=floor(texture2D(artDepth,imageUv).rg*255.+.5);
          float weight=dot(bits,vec2(256.,1.))/65535.;
          float metres=mix(limits.x,limits.y,weight);
          gl_FragDepth=(clipping.y/(clipping.y-clipping.x))*(1.-clipping.x/metres);
          pixel.rgb*=vec3(1.+outdoorTint*.043,1.+outdoorTint*.005,1.-outdoorTint*.034);
          pixel.rgb=mix(pixel.rgb,outdoorAir,smoothstep(outdoorFog.x,outdoorFog.y,metres)*outdoorFog.z);
          gl_FragColor=pixel;
          #include <colorspace_fragment>
        }`
    }));
    this.quad.frustumCulled=false;
    this.quad.onBeforeRender=(_r,_s,camera)=>{
      // A camera-specific 2-D drawing cannot truthfully be mirrored from a
      // different viewpoint. The 3-D world reflects normally; humans do not.
      uniforms.activeView.value=camera===portraitCamera?1:0;
      this.quad.material.uniforms.clipping.value.set(camera.near,camera.far);
      this.quad.material.uniformsNeedUpdate=true;
    };
    this.ink=ink;this.depth=depth;
    this.group=new T.Group();
    this.shadow=new T.Mesh(new T.BufferGeometry(),new T.ShaderMaterial({
      uniforms:{tone:{value:new T.Color('#312820')}},
      side:T.DoubleSide,transparent:true,depthWrite:false,
      vertexShader:`attribute float alpha; varying float level;
        void main(){level=alpha;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader:`uniform vec3 tone; varying float level;
        void main(){gl_FragColor=vec4(tone,level);
        #include <colorspace_fragment>
        }`
    }));
    this.shadow.onBeforeRender=(_r,_s,camera)=>{this.shadow.material.uniforms.tone.value.set(camera===portraitCamera?'#312820':'#36423e');};
    this.shadow.frustumCulled=false;
    this.shadow.renderOrder=-1;
    this.group.add(this.shadow,this.quad);root.add(this.group);
  }
  async update({box,ink,depthMap,anchor,space,shadow},frame) {
    this.quad.position.set(...anchor);
    const [l,t,r,b]=box, u=this.quad.material.uniforms;
    // WebGL 2 storage is immutable once uploaded. An evolving projected pose
    // changes its crop extent; replace its storage instead of silently applying
    // a different-sized image to the original (which froze front/pose data).
    const size=[r-l,b-t];
    if(!this.size || size[0]!==this.size[0] || size[1]!==this.size[1]) {
      this.ink.dispose();this.depth.dispose();
      this.ink=u.ink.value=inkTexture(true);
      this.depth=u.artDepth.value=inkTexture();
      this.size=size;
      this.lastInk=this.lastZ=undefined;
    }
    u.box.value.set(2*l/frame.w-1,1-2*b/frame.h,2*r/frame.w-1,1-2*t/frame.h);
    u.limits.value.set(...space);
    const look=frame.actorLook;
    if(look){
      u.outdoorFog.value.set(look.near,look.far,1);
      u.outdoorAir.value.copy(look.color);
      u.outdoorTint.value=look.tint;
    } else {
      u.outdoorFog.value.z=0;u.outdoorTint.value=0;
    }
    const pos=[],alpha=[];
    for(const row of shadow) for(let i=0;i<row.rim.length;i++){
      pos.push(...row.center,...row.rim[i],...row.rim[(i+1)%row.rim.length]);
      alpha.push(row.alpha,0.,0.);
    }
    this.shadow.geometry.dispose();
    this.shadow.geometry=new T.BufferGeometry();
    this.shadow.geometry.setAttribute('position',new T.Float32BufferAttribute(pos,3));
    this.shadow.geometry.setAttribute('alpha',new T.Float32BufferAttribute(alpha,1));
    this.shadow.visible=alpha.length>0;
    const jobs=[];
    if(this.lastInk!==ink){jobs.push(load(this.ink,ink));this.lastInk=ink;}
    if(this.lastZ!==depthMap){jobs.push(load(this.depth,depthMap));this.lastZ=depthMap;}
    await Promise.all(jobs);
  }
}

// Not a 3-D ghost skin: a precise illustrated cast plane anchored in the
// WebGL scene. Physical walls, foliage and foreground props occlude it.
export class Apparition {
  constructor(root) {
    const canvas=document.createElement('canvas');
    canvas.width=256;canvas.height=320;
    this.ctx=canvas.getContext('2d');
    this.tex=new T.CanvasTexture(canvas);
    this.tex.colorSpace=T.SRGBColorSpace;
    this.sprite=new T.Sprite(new T.SpriteMaterial({map:this.tex,transparent:true,
      depthTest:true,depthWrite:false,alphaTest:.018,fog:false}));
    root.add(this.sprite);
  }
  async update({anchor,size,art,opaqueDepth}) {
    this.opaqueDepth=opaqueDepth;
    this.sprite.visible=true;
    this.sprite.position.set(...anchor);
    this.sprite.scale.set(...size,1);
    if(this.last===art)return;
    const image=new Image();image.src='data:image/png;base64,'+art;
    await image.decode();
    const canvas=this.ctx.canvas;
    const {naturalWidth:w,naturalHeight:h}=image;
    // The texture storage follows the generated plate, not a fixed artwork size.
    // Keep old 256x320 plates byte-identical and avoid clipping larger head plates.
    if(canvas.width!==w || canvas.height!==h) {
      this.tex.dispose();
      canvas.width=w;canvas.height=h;
      this.tex=new T.CanvasTexture(canvas);
      this.tex.colorSpace=T.SRGBColorSpace;
      this.sprite.material.map=this.tex;
      this.sprite.material.needsUpdate=true;
    }
    this.ctx.clearRect(0,0,w,h);
    this.ctx.drawImage(image,0,0);
    this.tex.needsUpdate=true;
    this.last=art;
  }
}
