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
    float dir = uDirection >= 0.0 ? 1.0 : -1.0;

    float coord = dir > 0.0 ? (vUv.x + vUv.y) * 0.5 : ((1.0 - vUv.x) + vUv.y) * 0.5;
    float edgePos = mix(-0.15, 1.15, p);
    float dist = coord - edgePos;

    float maskB = 1.0 - smoothstep(-0.025, 0.025, dist);
    vec2 uvB = vUv + vec2(0.04 * (1.0 - p) * dir, -0.04 * (1.0 - p));
    vec3 colA = sampleA(vUv);
    vec3 colB = sampleB(uvB);

    vec3 base = mix(colA, colB, maskB);
    float glowLine = exp(-abs(dist) * 34.0) * sin(p * 3.14159265) * inten;
    vec3 neon = mix(vec3(0.75, 0.45, 1.0), vec3(1.0, 1.0, 1.0), exp(-abs(dist) * 90.0));
    vec3 color = base + neon * glowLine * 1.1;
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
