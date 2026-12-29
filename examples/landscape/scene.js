// Perspective camera inside three equirectangular panoramas. No network at render time.
async urls => {
  const images = await Promise.all(urls.map(async src => {
    const img = new Image();
    img.src = src;
    await img.decode();
    return img;
  }));
  const surface = document.createElement('canvas');
  const canvas = document.createElement('canvas');
  surface.width = canvas.width = 960;
  surface.height = canvas.height = 540;
  const ctx = canvas.getContext('2d');
  const gl = surface.getContext('webgl2', {alpha: false});
  const program = gl.createProgram();
  function shader(type, code) {
    const s = gl.createShader(type);
    gl.shaderSource(s, '#version 300 es\n' + code);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program, s);
  }
  shader(gl.VERTEX_SHADER, `
    void main(){
      vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
      gl_Position = vec4(p*2.-1., 0., 1.);
    }`);
  shader(gl.FRAGMENT_SHADER, `
    precision highp float;
    uniform sampler2D sky;
    uniform vec3 camera;
    uniform float time;
    uniform bool ocean;
    out vec4 outColor;
    void main() {
      vec2 xy = (gl_FragCoord.xy - vec2(480.,270.))/480.;
      float a = radians(camera.y);
      vec3 v = normalize(vec3(xy*tan(radians(camera.z)*0.5),1.));
      v.yz = mat2(cos(a),-sin(a),sin(a),cos(a)) * v.yz;
      vec2 uv = vec2(0.5 + atan(v.x,v.z)/6.2831853 + camera.x/360.,
                     0.5 - asin(v.y)/3.14159265);
      vec3 color = texture(sky,uv).rgb;
      if (ocean && uv.y > 0.505) {
        float glint = sin(uv.y*2600.+time*3.+sin(uv.x*510.+uv.y*620.+time*4.));
        color += vec3(0.16,0.11,0.05)*smoothstep(0.86,1.,glint)*pow(color.r,4.);
      }
      outColor = vec4(color,1.);
    }`);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  const u = key => gl.getUniformLocation(program, key);
  const camera = u('camera'), time = u('time'), ocean = u('ocean');
  function bird(x, y, w, t) {
    const h = w*(0.21+0.29*Math.cos(t*6.2));
    ctx.fillStyle = '#30264c';
    ctx.beginPath();
    ctx.moveTo(x-w,y-h);
    ctx.quadraticCurveTo(x-w*.34,y-h-1,x,y);
    ctx.quadraticCurveTo(x+w*.34,y-h-1,x+w,y-h);
    ctx.quadraticCurveTo(x+w*.45,y-h+2,x,y+2.4);
    ctx.quadraticCurveTo(x-w*.45,y-h+2,x-w,y-h);
    ctx.fill();
  }
  function meteor(t,x,y,k) {
    if(t<0 || t>1) return;
    ctx.save();
    ctx.translate(x-t*k*430,y+t*k*196);
    ctx.rotate(-.428);
    const g = ctx.createLinearGradient(0,0,k*225,0);
    g.addColorStop(0,'#fff'); g.addColorStop(.2,'#a5ffffcc'); g.addColorStop(1,'#7acaff00');
    ctx.globalAlpha = Math.sin(Math.PI*t);
    ctx.shadowColor = '#63ceff'; ctx.shadowBlur = 9;
    ctx.fillStyle = g; ctx.fillRect(0,0,k*225,1.8*k);
    ctx.beginPath();ctx.arc(0,0,2.2*k,0,Math.PI*2);ctx.fill();
    ctx.restore();
  }
  window.renderFrame = frame => {
    const shot = Math.floor(frame/72), t = (frame%72)/24;
    const pose = [
      [-45+4*t, 15.5-2.4*t, 62-3*t],
      [77+6*t, 4.5-.7*t, 80-2*t],
      [23+5*t, 17+2.5*t, 74+2*t],
    ][shot];
    if (frame%72===0) gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,images[shot]);
    gl.uniform3fv(camera,pose); gl.uniform1f(time,t); gl.uniform1i(ocean,shot===1);
    gl.drawArrays(gl.TRIANGLES,0,3);
    ctx.drawImage(surface,0,0);
    if(shot===1) for(let i=0;i<6;i++)
      bird(450-102*t+38*i,148+16*Math.sin(i*2.4)+10*Math.sin(t+i),6+2*(i%3),t+i);
    if(shot===2) {
      meteor((t-.43)*1.1,594,15,1);
      meteor((t-1.42)*1.4,963,37,.63);
    }
    return canvas.toDataURL('image/png').split(',')[1];
  };
}
