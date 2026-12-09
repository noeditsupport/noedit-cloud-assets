precision highp float;
varying vec2 vUv;

uniform sampler2D uTexA;
uniform sampler2D uTexB;
uniform float uProgress;
uniform float uAspect;
uniform float uTime;
uniform float uIntensity;
uniform float uDirection;

vec3 sampleA(vec2 uv) {
    return texture2D(uTexA, clamp(uv, 0.0, 1.0)).rgb;
}

vec3 sampleB(vec2 uv) {
    return texture2D(uTexB, clamp(uv, 0.0, 1.0)).rgb;
}

void main() {
    float p = clamp(uProgress, 0.0, 1.0);
    float ease = p * p * (3.0 - 2.0 * p);
    float dx = abs(vUv.x - 0.5);
    float gapHalf = ease * 0.52;

    vec2 uvB = (vUv - 0.5) * mix(0.92, 1.0, ease) + 0.5;
    vec3 colB = sampleB(uvB);

    float sideSign = vUv.x < 0.5 ? 1.0 : -1.0;
    vec2 uvA = vec2(vUv.x + sideSign * gapHalf, vUv.y);
    vec3 colA = sampleA(uvA);

    float isCurtain = smoothstep(gapHalf - 0.012, gapHalf + 0.012, dx);
    float shadow = 1.0 - 0.35 * exp(-max(0.0, gapHalf - dx) * 24.0) * (1.0 - isCurtain) * sin(p * 3.14159265);
    vec3 color = mix(colB * shadow, colA, isCurtain);
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
