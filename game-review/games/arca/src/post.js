// ARCA — post-processing: bloom + anime grade (speed lines, chromatic split, vignette, flashes).
import * as THREE from 'three';
import { EffectComposer } from '../vendor/addons/postprocessing/EffectComposer.js';
import { RenderPass } from '../vendor/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from '../vendor/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from '../vendor/addons/postprocessing/ShaderPass.js';
import { OutputPass } from '../vendor/addons/postprocessing/OutputPass.js';
import { FXAAPass } from '../vendor/addons/postprocessing/FXAAPass.js';

const Grade = {
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uSpeed: { value: 0 }, uHurt: { value: 0 }, uFlash: { value: 0 }, uSlow: { value: 0 }, uAspect: { value: 1 }, uPerfect: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime, uSpeed, uHurt, uFlash, uSlow, uAspect, uPerfect; varying vec2 vUv;
    float h(float x){ return fract(sin(x*91.3)*43758.5); }
    void main(){
      vec2 c = vUv - 0.5; c.x *= uAspect; float r = length(c); float a = atan(c.y, c.x);
      float ca = 0.0025 * uSpeed + 0.004 * uSlow;
      vec2 dir = normalize(vUv - 0.5 + 1e-5);
      vec3 col; col.r = texture2D(tDiffuse, vUv + dir * ca * r).r; col.g = texture2D(tDiffuse, vUv).g; col.b = texture2D(tDiffuse, vUv - dir * ca * r).b;
      // anime speed lines: thin radial streaks near the edge
      float seg = floor(a * 70.0 / 6.2831 + 35.0); float lineN = h(seg + floor(uTime * 18.0));
      float streak = step(0.72, lineN) * smoothstep(0.32, 0.62, r) * smoothstep(0.0, 0.012, 0.5 - abs(fract(a * 70.0 / 6.2831) - 0.5)) ;
      col += vec3(1.0, 0.95, 0.9) * streak * uSpeed * 0.55;
      // flash-time (perfect dodge): desaturate + blue tint + ring
      float lum = dot(col, vec3(0.299, 0.587, 0.114));
      col = mix(col, vec3(lum) * vec3(0.7, 0.85, 1.25), uSlow * 0.65);
      // grade: lift shadows to violet, warm highlights
      col = col * vec3(1.02, 0.98, 1.04) + vec3(0.012, 0.0, 0.03) * (1.0 - lum);
      col = mix(vec3(lum), col, 1.12);
      // vignette + hurt
      float vig = smoothstep(0.95, 0.35, r);
      col *= mix(0.72, 1.0, vig);
      col = mix(col, vec3(0.9, 0.05, 0.12), uHurt * (1.0 - vig) * 0.7);
      col += vec3(1.0, 0.85, 0.6) * uPerfect * (1.0 - vig) * 0.35;
      col += uFlash;
      gl_FragColor = vec4(col, 1.0);
    }`,
};

export function createPost(renderer, scene, camera, quality) {
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const size = renderer.getSize(new THREE.Vector2());
  const bloom = new UnrealBloomPass(new THREE.Vector2(size.x / 2, size.y / 2), 0.75, 0.55, 0.86);
  composer.addPass(bloom);
  const grade = new ShaderPass(Grade); composer.addPass(grade);
  composer.addPass(new OutputPass());
  let fxaa = null; if (quality >= 1) { fxaa = new FXAAPass(); composer.addPass(fxaa); }
  return {
    composer, bloom, grade: grade.uniforms,
    resize(w, h) { composer.setSize(w, h); grade.uniforms.uAspect.value = w / h; },
    render() { composer.render(); },
  };
}
