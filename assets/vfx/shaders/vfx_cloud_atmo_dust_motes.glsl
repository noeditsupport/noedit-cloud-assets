precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float moteHash(vec2 p) {
    return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453);
}
float moteLayer(vec2 uv, float scale, float t, float dens) {
    vec2 p = uv * scale + vec2(sin(t * 0.35) * 0.4, -t * 0.25);
    vec2 id = floor(p);
    vec2 f = fract(p) - vec2(0.5);
    float h = moteHash(id);
    if (h > dens) return 0.0;
    vec2 pos = vec2(sin(t * 0.7 + h * 12.0), cos(t * 0.6 + h * 19.0)) * 0.28;
    float d = length(f - pos);
    float rad = 0.09 + 0.14 * moteHash(id + vec2(3.7, 8.2));
    float twinkle = 0.45 + 0.55 * sin(t * 2.2 + h * 25.0);
    return smoothstep(rad, 0.0, d) * twinkle;
}
void main() {
    vec2 uv = vTexCoords;
    vec4 base = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = base;
        return;
    }
    float safeAspect = max(uAspectRatio, 0.0001);
    float inten = clamp(uIntensity, 0.0, 1.0);
    vec2 pUv = vec2(uv.x * safeAspect, uv.y);
    float t = uTime * (0.6 + uSpeed * 1.8);
    float dens = 0.22 + 0.48 * clamp(uParam3, 0.0, 1.0);

    float m1 = moteLayer(pUv, 6.5, t, dens);
    float m2 = moteLayer(pUv + vec2(2.7, 5.1), 11.5, t * 0.75, dens) * 0.65;
    vec3 warmTint = mix(vec3(1.0, 0.94, 0.78), vec3(1.0, 0.76, 0.38), clamp(uParam4, 0.0, 1.0));
    vec3 col = base.rgb + warmTint * (m1 + m2) * inten * 0.72;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
