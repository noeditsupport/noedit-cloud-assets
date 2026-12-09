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
    float aspect = max(uAspect, 0.25);
    float inten = clamp(uIntensity, 0.2, 2.0);
    float peak = sin(p * 3.14159265);
    float rad = 0.032 * peak * inten;

    vec3 accA = sampleA(vUv) * 0.2;
    vec3 accB = sampleB(vUv) * 0.2;
    for (int i = 0; i < 8; i++) {
        float ang = float(i) * 0.78539816;
        vec2 off = vec2(cos(ang) / aspect, sin(ang)) * rad;
        vec3 sA = sampleA(vUv + off);
        vec3 sB = sampleB(vUv + off);
        accA += sA * 0.1 + pow(max(sA - 0.55, 0.0), vec3(2.0)) * 0.14 * peak;
        accB += sB * 0.1 + pow(max(sB - 0.55, 0.0), vec3(2.0)) * 0.14 * peak;
    }

    vec3 color = mix(accA, accB, smoothstep(0.18, 0.82, p));
    color += vec3(0.05, 0.04, 0.03) * peak;
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
