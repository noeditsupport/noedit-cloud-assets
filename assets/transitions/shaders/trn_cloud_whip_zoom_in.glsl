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
    vec2 center = vec2(0.5);
    vec2 d = vUv - center;

    float zoomA = mix(1.0, 0.35, pow(p, 1.8));
    float zoomB = mix(2.2, 1.0, 1.0 - pow(1.0 - p, 2.2));
    float blurStr = peak * 0.14 * inten;

    vec3 accA = vec3(0.0);
    vec3 accB = vec3(0.0);
    for (int i = 0; i < 6; i++) {
        float t = (float(i) / 5.0 - 0.5) * blurStr;
        vec2 uvA = center + d * (zoomA * (1.0 - t));
        vec2 uvB = center + d * (zoomB * (1.0 + t));
        accA += sampleA(uvA);
        accB += sampleB(uvB);
    }
    accA /= 6.0;
    accB /= 6.0;

    float fringe = peak * 0.018 * inten;
    vec3 colA = vec3(
        sampleA(center + d * (zoomA - fringe)).r,
        accA.g,
        sampleA(center + d * (zoomA + fringe)).b
    );
    vec3 colB = vec3(
        sampleB(center + d * (zoomB + fringe)).r,
        accB.g,
        sampleB(center + d * (zoomB - fringe)).b
    );
    float mixW = smoothstep(0.32, 0.68, p);
    vec3 color = mix(mix(accA, colA, 0.55), mix(accB, colB, 0.55), mixW);
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
