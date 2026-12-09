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
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float vnoise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void main() {
    float p = clamp(uProgress, 0.0, 1.0);
    float inten = clamp(uIntensity, 0.2, 2.0);
    float peak = sin(p * 3.14159265);

    float n = vnoise(vUv * 4.0 + vec2(p * 2.2, -p * 1.4)) * 0.65
            + vnoise(vUv * 9.0 - vec2(p * 1.7, p * 2.5)) * 0.35;

    float edge = smoothstep(0.0, 0.75, length(vUv - vec2(0.5, 0.55)));
    float burnMask = smoothstep(0.18, 0.92, peak * 1.25 + n * 0.55 + edge * 0.25 - 0.35);

    vec3 colA = sampleA(vUv);
    vec3 colB = sampleB(vUv);
    float reveal = smoothstep(0.25, 0.75, p + (n - 0.5) * 0.25);
    vec3 base = mix(colA, colB, reveal);

    vec3 amber = vec3(1.0, 0.42, 0.10);
    vec3 gold = vec3(1.0, 0.82, 0.40);
    vec3 hot = vec3(1.0, 0.96, 0.88);
    vec3 fire = mix(amber, gold, clamp(n * 1.3, 0.0, 1.0));
    fire = mix(fire, hot, smoothstep(0.55, 0.95, burnMask * peak));

    vec3 color = base + fire * burnMask * peak * 1.15 * inten;
    color = mix(color, fire, clamp(burnMask * peak * 0.55, 0.0, 0.75));
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
