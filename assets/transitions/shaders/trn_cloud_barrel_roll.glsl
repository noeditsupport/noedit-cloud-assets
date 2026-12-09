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

float easeInOutCubic(float t) {
    return t < 0.5 ? 4.0 * t * t * t : 1.0 - pow(-2.0 * t + 2.0, 3.0) * 0.5;
}

vec2 barrelRotate(vec2 uv, float angle, float aspect, float barrel) {
    vec2 p = uv - 0.5;
    p.x *= aspect;
    float r2 = dot(p, p);
    p *= (1.0 + barrel * r2);
    float c = cos(angle);
    float s = sin(angle);
    vec2 rot = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
    rot.x /= aspect;
    return rot + 0.5;
}

void main() {
    float p = clamp(uProgress, 0.0, 1.0);
    float aspect = max(uAspect, 0.25);
    float dir = uDirection >= 0.0 ? 1.0 : -1.0;
    float inten = clamp(uIntensity, 0.2, 2.0);
    float e = easeInOutCubic(p);
    float peak = sin(p * 3.14159265);

    float angleA = dir * e * 3.14159265;
    float angleB = dir * (e - 1.0) * 3.14159265;
    float barrel = peak * 0.45 * inten;

    vec2 uvA = barrelRotate(vUv, angleA, aspect, barrel);
    vec2 uvB = barrelRotate(vUv, angleB, aspect, barrel);
    vec2 uvA2 = barrelRotate(vUv, angleA - dir * 0.06 * peak, aspect, barrel);
    vec2 uvB2 = barrelRotate(vUv, angleB + dir * 0.06 * peak, aspect, barrel);

    vec3 colA = mix(sampleA(uvA), sampleA(uvA2), 0.35 * peak);
    vec3 colB = mix(sampleB(uvB), sampleB(uvB2), 0.35 * peak);
    float m = smoothstep(0.35, 0.65, p);
    vec3 color = mix(colA, colB, m);
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
