precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float snowHash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float snowLayer(vec2 uv, float scale, float t, float wind, float dens) {
    vec2 p = uv * scale;
    p.y += t;
    p.x += sin(p.y * 0.7 + t * 0.5) * wind;
    vec2 id = floor(p);
    vec2 f = fract(p) - vec2(0.5);
    float h = snowHash(id);
    if (h > dens) return 0.0;
    vec2 jitter = (vec2(snowHash(id + vec2(1.7, 3.1)), snowHash(id + vec2(5.2, 1.3))) - vec2(0.5)) * 0.65;
    float d = length(f - jitter);
    float rad = 0.08 + 0.10 * snowHash(id + vec2(9.1, 2.4));
    return smoothstep(rad, rad * 0.15, d);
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
    float t = uTime * (0.9 + uSpeed * 2.8);
    float dens = 0.20 + 0.55 * clamp(uParam3, 0.0, 1.0);
    float wind = 0.15 + 0.65 * clamp(uParam4, 0.0, 1.0);

    float nearFlakes = snowLayer(pUv, 10.0, t * 1.4, wind, dens);
    float farFlakes = snowLayer(pUv + vec2(4.2, 1.7), 18.0, t * 0.85, wind * 0.6, dens) * 0.6;
    float snow = clamp((nearFlakes + farFlakes) * inten, 0.0, 1.0);

    vec3 col = mix(base.rgb, vec3(0.96, 0.98, 1.0), snow * 0.92);
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
