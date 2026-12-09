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

    float pulse = pow(abs(sin(p * 3.14159265 * 3.0)), 2.2);
    float env = sin(p * 3.14159265);
    float flash = clamp(pulse * env * 1.25 * inten, 0.0, 1.0);

    float zoom = 1.0 - 0.05 * flash;
    vec2 zUv = (vUv - 0.5) * zoom + 0.5;
    vec3 colA = sampleA(zUv);
    vec3 colB = sampleB(zUv);

    float cut = smoothstep(0.46, 0.54, p);
    vec3 base = mix(colA, colB, cut);
    vec3 boosted = (base - 0.5) * (1.0 + 0.45 * flash) + 0.5;
    vec3 color = mix(boosted, vec3(1.0, 0.99, 0.96), flash * 0.82);
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
