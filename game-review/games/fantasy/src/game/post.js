// 잿빛 맹세 — 후처리: 블룸(>1만) → 색보정(비네트·색수차·분할 톤·대비·피격 붉음·슬로모 탈색·섬광) → 출력 → FXAA
import * as THREE from 'three';
import { EffectComposer } from '../../vendor/addons/postprocessing/EffectComposer.js';
import { RenderPass } from '../../vendor/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from '../../vendor/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from '../../vendor/addons/postprocessing/ShaderPass.js';
import { OutputPass } from '../../vendor/addons/postprocessing/OutputPass.js';
import { FXAAPass } from '../../vendor/addons/postprocessing/FXAAPass.js';

const Grade = {
  uniforms: {
    tDiffuse: { value: null }, uAspect: { value: 1 }, uCA: { value: 0 }, uHurt: { value: 0 }, uSlow: { value: 0 }, uFlash: { value: 0 },
    uFlashCol: { value: new THREE.Color(1, 1, 1) }, uVig: { value: 0.42 }, uWarm: { value: new THREE.Color(1.06, 0.98, 0.88) }, uCool: { value: new THREE.Color(0.86, 0.94, 1.1) }, uTime: { value: 0 }, uLow: { value: 0 },
  },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse; uniform float uAspect, uCA, uHurt, uSlow, uFlash, uVig, uTime, uLow; uniform vec3 uFlashCol, uWarm, uCool; varying vec2 vUv;
    void main(){
      vec2 c = vUv - 0.5; vec2 ca = c * vec2(uAspect, 1.0); float r = length(ca);
      vec3 col;
      float k = uCA * 0.012 * (0.3 + r);
      if (k > 0.0001) { col.r = texture2D(tDiffuse, vUv + c * k).r; col.g = texture2D(tDiffuse, vUv).g; col.b = texture2D(tDiffuse, vUv - c * k).b; }
      else col = texture2D(tDiffuse, vUv).rgb;
      float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
      // 분할 톤: 어두운 곳 차갑게, 밝은 곳 따뜻하게
      float hl = smoothstep(0.08, 0.9, lum);
      col *= mix(uCool, uWarm, hl);
      // 대비(로그 공간 근사) + 채도
      col = max(col, 0.0);
      col = pow(col, vec3(1.08)) * 1.06;
      lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col = mix(vec3(lum), col, 1.08 - uSlow * 0.75);
      col = mix(col, vec3(lum) * vec3(0.75, 0.9, 1.25), uSlow * 0.35);
      // 비네트 + 피격 가장자리
      float vig = smoothstep(1.05, 0.25, r);
      col *= mix(1.0 - uVig, 1.0, vig);
      col = mix(col, vec3(0.55, 0.02, 0.04) * (0.6 + 0.4 * sin(uTime * 9.0)), uHurt * (1.0 - vig) * 0.85);
      col = mix(col, vec3(0.5, 0.0, 0.02), uLow * (1.0 - vig) * 0.45);
      col += uFlashCol * uFlash;
      gl_FragColor = vec4(col, 1.0);
    }`,
};

export function createPost(renderer, scene, camera) {
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const size = renderer.getSize(new THREE.Vector2());
  const bloom = new UnrealBloomPass(new THREE.Vector2(size.x, size.y), 0.62, 0.42, 1.0);
  composer.addPass(bloom);
  const grade = new ShaderPass(Grade); composer.addPass(grade);
  composer.addPass(new OutputPass());
  const fxaa = new FXAAPass(); composer.addPass(fxaa);
  const U = grade.uniforms;
  const fx = { ca: 0, flash: 0, hurt: 0, slow: 0 };
  return {
    composer, bloom, U, fx,
    setSize(w, h, pr) { composer.setPixelRatio(pr); composer.setSize(w, h); U.uAspect.value = w / h; },
    kick(o) { if (o.ca) fx.ca = Math.max(fx.ca, o.ca); if (o.flash) { fx.flash = Math.max(fx.flash, o.flash); if (o.color) U.uFlashCol.value.set(o.color); else U.uFlashCol.value.setRGB(1, 1, 1); } if (o.hurt) fx.hurt = Math.max(fx.hurt, o.hurt); },
    render(dt, t, slow, lowHp) {
      fx.ca = Math.max(0, fx.ca - dt * 3.5); fx.flash = Math.max(0, fx.flash - dt * 5); fx.hurt = Math.max(0, fx.hurt - dt * 2.2);
      fx.slow += ((slow ? 1 : 0) - fx.slow) * Math.min(1, dt * 12);
      U.uCA.value = fx.ca; U.uFlash.value = fx.flash; U.uHurt.value = fx.hurt; U.uSlow.value = fx.slow; U.uTime.value = t; U.uLow.value = lowHp;
      composer.render(dt);
    },
  };
}
