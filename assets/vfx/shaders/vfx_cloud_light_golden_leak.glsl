precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

void main() {
    vec2 uv = vTexCoords;
    vec4 base = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = base;
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float t = uTime * (0.5 + uSpeed * 1.8);
    float sweep = sin(t) * 0.35 + 0.5;
    float d1 = length(uv - vec2(sweep * 0.65, 0.25 + 0.2 * cos(t * 0.8)));
    float d2 = length(uv - vec2(1.0 - sweep * 0.5, 0.78 + 0.15 * sin(t * 1.1)));

    float spread = 0.35 + 0.45 * clamp(uParam3, 0.0, 1.0);
    float leak1 = exp(-d1 * d1 / (spread * spread * 0.45));
    float leak2 = exp(-d2 * d2 / (spread * spread * 0.55));
    float warmth = clamp(uParam4, 0.0, 1.0);

    vec3 c1 = mix(vec3(1.0, 0.78, 0.38), vec3(1.0, 0.52, 0.14), warmth);
    vec3 c2 = mix(vec3(1.0, 0.88, 0.58), vec3(0.98, 0.38, 0.22), warmth);
    vec3 glow = clamp((c1 * leak1 + c2 * leak2 * 0.75) * inten * 0.72, 0.0, 1.0);

    vec3 screened = 1.0 - (1.0 - base.rgb) * (1.0 - glow);
    gl_FragColor = vec4(clamp(screened, 0.0, 1.0), base.a);
}
