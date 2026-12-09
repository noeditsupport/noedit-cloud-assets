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

float hash21(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void main() {
    float p = clamp(uProgress, 0.0, 1.0);
    float inten = clamp(uIntensity, 0.2, 2.0);
    float peak = sin(p * 3.14159265);

    float barY = fract(1.0 - p * 1.35);
    float barMask = exp(-abs(vUv.y - barY) * 14.0) * peak;

    float wobble = sin(vUv.y * 50.0 + p * 30.0) * 0.015 * peak * inten + barMask * 0.09 * inten;
    vec2 uvW = vec2(vUv.x + wobble, vUv.y);

    float cOff = (0.014 + 0.03 * barMask) * peak * inten;
    vec3 colA = vec3(sampleA(uvW + vec2(cOff, 0.0)).r, sampleA(uvW).g, sampleA(uvW - vec2(cOff, 0.0)).b);
    vec3 colB = vec3(sampleB(uvW - vec2(cOff, 0.0)).r, sampleB(uvW).g, sampleB(uvW + vec2(cOff, 0.0)).b);

    float cut = smoothstep(0.32, 0.68, p + (vUv.y - 0.5) * 0.18);
    vec3 color = mix(colA, colB, cut);

    float scan = 1.0 - 0.14 * peak * (0.5 + 0.5 * sin(vUv.y * 240.0));
    float snow = (hash21(floor(vUv * vec2(180.0, 90.0)) + floor(p * 24.0)) - 0.5) * 0.55 * (barMask + 0.2 * peak);
    color = color * scan + vec3(snow);
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
