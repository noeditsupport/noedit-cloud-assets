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
    float env = peak * peak;

    float sx = sin(p * 42.0) * 0.048 * env * inten;
    float sy = cos(p * 37.0 + 1.2) * 0.036 * env * inten;
    float rot = sin(p * 29.0) * 0.06 * env * inten;

    vec2 d = vUv - 0.5;
    float c = cos(rot);
    float s = sin(rot);
    vec2 rUv = vec2(d.x * c - d.y * s, d.x * s + d.y * c) * (1.0 - 0.08 * env) + 0.5 + vec2(sx, sy);

    float rgbOff = 0.016 * env * inten;
    vec3 colA = vec3(
        sampleA(rUv + vec2(rgbOff, 0.0)).r,
        sampleA(rUv).g,
        sampleA(rUv - vec2(rgbOff, 0.0)).b
    );
    vec3 colB = vec3(
        sampleB(rUv - vec2(rgbOff, 0.0)).r,
        sampleB(rUv).g,
        sampleB(rUv + vec2(rgbOff, 0.0)).b
    );

    float cutMix = smoothstep(0.42, 0.58, p);
    vec3 color = mix(colA, colB, cutMix);
    color += vec3(0.08, 0.09, 0.12) * pow(env, 2.0);
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
