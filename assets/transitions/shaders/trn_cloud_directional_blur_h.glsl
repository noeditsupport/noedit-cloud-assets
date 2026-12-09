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
    float ease = p * p * (3.0 - 2.0 * p);
    float peak = sin(p * 3.14159265);

    float slideA = dir * ease * 0.35;
    float slideB = dir * (ease - 1.0) * 0.35;
    float blurSpan = 0.085 * peak * inten;

    vec3 accA = vec3(0.0);
    vec3 accB = vec3(0.0);
    for (int i = 0; i < 7; i++) {
        float t = (float(i) / 6.0 - 0.5) * blurSpan;
        accA += sampleA(vec2(vUv.x + slideA + t, vUv.y));
        accB += sampleB(vec2(vUv.x + slideB + t, vUv.y));
    }
    accA /= 7.0;
    accB /= 7.0;

    vec3 color = mix(accA, accB, smoothstep(0.22, 0.78, p));
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
