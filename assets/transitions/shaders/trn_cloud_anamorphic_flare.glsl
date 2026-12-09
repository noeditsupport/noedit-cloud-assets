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
    float inten = clamp(uIntensity, 0.2, 2.0);
    float peak = sin(p * 3.14159265);

    vec3 colA = sampleA(vUv);
    vec3 colB = sampleB(vUv);
    vec3 base = mix(colA, colB, smoothstep(0.28, 0.72, p));

    float sweepY = mix(0.2, 0.8, p);
    float dy = abs(vUv.y - sweepY);
    float dx = abs(vUv.x - 0.5);

    float streak = exp(-dy * (24.0 - 14.0 * peak)) * exp(-dx * 1.4);
    float core = exp(-dy * 48.0) * exp(-dx * 4.5);
    float halo = exp(-length(vec2((vUv.x - 0.5) * 1.1, (vUv.y - sweepY) * 2.2)) * 3.2);

    vec3 cyanTint = vec3(0.22, 0.74, 0.98);
    vec3 hotCore = vec3(1.0, 0.99, 0.97);
    vec3 flare = (cyanTint * (streak * 1.15 + halo * 0.55) + hotCore * (core * 1.35 + peak * peak * 0.35)) * peak * inten;

    vec3 color = 1.0 - (1.0 - base) * (1.0 - clamp(flare, 0.0, 1.0));
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
