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

float hash11(float x) {
    return fract(sin(x * 127.1 + 311.7) * 43758.5453);
}

void main() {
    float p = clamp(uProgress, 0.0, 1.0);
    float inten = clamp(uIntensity, 0.2, 2.0);
    float peak = sin(p * 3.14159265);

    float band = floor(vUv.y * 12.0);
    float stepT = floor(p * 16.0);
    float rnd = hash11(band + stepT * 13.7);
    float shift = (rnd - 0.5) * 0.28 * peak * inten;
    float chroma = 0.024 * peak * inten;

    vec2 uvS = vec2(vUv.x + shift, vUv.y);
    vec3 colA = vec3(
        sampleA(uvS + vec2(chroma, 0.0)).r,
        sampleA(uvS).g,
        sampleA(uvS - vec2(chroma, 0.0)).b
    );
    vec3 colB = vec3(
        sampleB(uvS - vec2(chroma, 0.0)).r,
        sampleB(uvS).g,
        sampleB(uvS + vec2(chroma, 0.0)).b
    );

    float bandThresh = hash11(band * 3.17);
    float useB = step(bandThresh, p);
    float smoothMix = smoothstep(0.25, 0.75, p);
    vec3 color = mix(mix(colA, colB, useB), mix(colA, colB, smoothMix), 0.35);

    float neonEdge = smoothstep(0.92, 1.0, abs(sin(vUv.y * 12.0 * 3.14159265))) * peak * 0.45;
    color += vec3(0.0, 0.92, 1.0) * neonEdge;
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
