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

vec2 swirlUv(vec2 uv, float angleStr, float aspect) {
    vec2 p = uv - 0.5;
    p.x *= aspect;
    float r = length(p);
    float twist = max(0.0, 1.0 - r * 1.25);
    float ang = twist * twist * angleStr;
    float c = cos(ang);
    float s = sin(ang);
    vec2 rot = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
    rot.x /= aspect;
    return rot + 0.5;
}

void main() {
    float p = clamp(uProgress, 0.0, 1.0);
    float aspect = max(uAspect, 0.25);
    float inten = clamp(uIntensity, 0.2, 2.0);
    float dir = uDirection >= 0.0 ? 1.0 : -1.0;
    float peak = sin(p * 3.14159265);

    float angA = dir * peak * 3.5 * inten;
    float angB = -dir * peak * 3.5 * inten;

    vec3 colA = sampleA(swirlUv(vUv, angA, aspect));
    vec3 colB = sampleB(swirlUv(vUv, angB, aspect));
    vec3 color = mix(colA, colB, smoothstep(0.25, 0.75, p));
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
