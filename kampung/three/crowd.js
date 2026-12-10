import * as T from './three.module.min.js';

const MAX=72;
export function buildCrowd(root, data, camera, fog) {
  if(!data)return {update:()=>{}};
  const w=data.width, h=data.height, [tw,th]=data.tile, [fw,fh,base]=data.basis;
  const sheet=new T.Texture();
  sheet.colorSpace=T.SRGBColorSpace;sheet.minFilter=T.LinearMipmapLinearFilter;
  sheet.magFilter=T.LinearFilter;
  const src=new Image();
  src.src='data:image/png;base64,'+data.png;
  const loaded=src.decode().then(()=>{sheet.image=src;sheet.needsUpdate=true;});
  const plane=new T.InstancedBufferGeometry();
  plane.setAttribute('position',new T.Float32BufferAttribute([-1,0,0,1,0,0,1,1,0,-1,1,0],3));
  plane.setIndex([0,1,2,0,2,3]);
  const anchor=new T.InstancedBufferAttribute(new Float32Array(MAX*4),4);
  const tile=new T.InstancedBufferAttribute(new Float32Array(MAX*2),2);
  plane.setAttribute('foot',anchor);
  plane.setAttribute('cell',tile);
  const uniforms={
    sheet:{value:sheet},tileSize:{value:new T.Vector2(tw/w,-th/h)}, screenRight:{value:new T.Vector2()},
    ratios:{value:new T.Vector3(fw,fh,base)}, activeView:{value:1},
    fogFar:{value:fog.far},fogNear:{value:fog.near},mist:{value:fog.color}
  };
  const mat=new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,alphaToCoverage:true,depthTest:true,depthWrite:true,
    vertexShader:`attribute vec4 foot; attribute vec2 cell;
      uniform vec2 tileSize,screenRight; uniform vec3 ratios;
      varying vec2 inkUv; varying float metres;
      void main(){
        vec3 point=foot.xyz;
        point.xz+=screenRight*position.x*(.5*ratios.x*foot.w);
        point.y+=(position.y-(1.-ratios.z))*ratios.y*foot.w;
        vec2 uv=vec2(position.x*.5+.5,1.-position.y);
        inkUv=cell+tileSize*uv;
        vec4 mv=modelViewMatrix*vec4(point,1.);
        metres=-mv.z;
        gl_Position=projectionMatrix*mv;
      }`,
    fragmentShader:`uniform float activeView,fogFar,fogNear; uniform sampler2D sheet; uniform vec3 mist;
      varying vec2 inkUv; varying float metres;
      void main(){
        if(activeView<.5)discard;
        vec4 ink=texture2D(sheet,inkUv);
        if(ink.a<.26)discard;
        gl_FragColor=vec4(mix(ink.rgb,mist,smoothstep(fogNear,fogFar,metres)),ink.a);
        #include <colorspace_fragment>
      }`
  });
  const mesh=new T.Mesh(plane,mat);mesh.frustumCulled=false;
  mesh.onBeforeRender=(_r,_s,c)=>{
    uniforms.activeView.value=c===camera?1:0;
    mat.uniformsNeedUpdate=true;
  };
  root.add(mesh);
  const contact=new T.InstancedBufferGeometry();
  contact.setAttribute('position',new T.Float32BufferAttribute([-1,0,-1,1,0,-1,1,0,1,-1,0,1],3));
  contact.setIndex([0,1,2,0,2,3]);
  contact.setAttribute('foot',anchor);
  const grades=new T.InstancedBufferAttribute(new Float32Array(MAX*2),2);
  contact.setAttribute('grade',grades);
  const shadow=new T.Mesh(contact,new T.ShaderMaterial({
    transparent:true,depthTest:true,depthWrite:false,side:T.DoubleSide,
    vertexShader:`attribute vec4 foot; attribute vec2 grade;
      varying vec2 uvLocal;
      void main(){
        uvLocal=position.xz;
        vec2 step=position.xz*foot.w*vec2(.122,.099);
        vec3 p=foot.xyz+vec3(step.x,.011+dot(step,grade),step.y);
        gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
      }`,
    fragmentShader:`varying vec2 uvLocal;
      void main(){
        float a=.28*pow(max(0.,1.-dot(uvLocal,uvLocal)),1.8);
        gl_FragColor=vec4(.027,.019,.016,a);
        #include <colorspace_fragment>
      }`
  }));
  shadow.frustumCulled=false; shadow.renderOrder=-1;
  shadow.onBeforeRender=(_r,_s,c)=>{
    shadow.geometry.instanceCount=c===camera?mesh.geometry.instanceCount:0;
  };
  root.add(shadow);
  return {async update(rows,basis) {
    await loaded;
    uniforms.screenRight.value.set(basis[1],-basis[0]);
    let k=0;
    for(const [x,y,z,height,wardrobe,style,face,pose,dx,dz] of rows){
      if(k>=MAX)break;
      const n=((data.wardrobes.indexOf(wardrobe)*6+style)*4+face)*16+pose;
      anchor.setXYZW(k,x,y,z,height);
      grades.setXY(k,dx,dz);
      tile.setXY(k,(n%data.columns)*tw/w,1.-Math.floor(n/data.columns)*th/h);
      k++;
    }
    plane.instanceCount=k;
    contact.instanceCount=k;
    anchor.needsUpdate=tile.needsUpdate=grades.needsUpdate=true;
    mesh.visible=shadow.visible=k>0;
  }};
}
