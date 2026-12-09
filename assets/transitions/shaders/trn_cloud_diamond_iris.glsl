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

    vec2 d = abs(vUv - 0.5);
    float manhattan = d.x * min(aspect, 1.6) + d.y;
    float maxR = 0.5 * min(aspect, 1.6) + 0.5 + 0.08;
    float radius = p * maxR;

    float maskB = 1.0 - smoothstep(radius - 0.045, radius + 0.02, manhattan);
    vec3 colA = sampleA(vUv);
    vec3 colB = sampleB((vUv - 0.5) * mix(1.08, 1.0, p) + 0.5);
    vec3 base = mix(colA, colB, maskB);

    float rim = exp(-abs(manhattan - radius) * 36.0) * sin(p * 3.14159265) * inten;
    vec3 color = base + vec3(0.85, 0.92, 1.0) * rim * 0.75;
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
