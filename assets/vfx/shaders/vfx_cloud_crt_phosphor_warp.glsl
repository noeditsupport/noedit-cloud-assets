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
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float curve = mix(0.0, 0.28, clamp(uParam3, 0.0, 1.0)) * inten;

    vec2 p = uv * 2.0 - 1.0;
    float r2 = dot(p, p);
    vec2 warped = p * (1.0 + curve * r2);
    vec2 crtUv = warped * 0.5 + 0.5;

    float jitter = sin(uTime * (12.0 + uSpeed * 35.0) + uv.y * 24.0) * 0.0025 * inten;
    crtUv.x += jitter;

    float inBounds = step(0.0, crtUv.x) * step(crtUv.x, 1.0) * step(0.0, crtUv.y) * step(crtUv.y, 1.0);
    vec2 safeUv = clamp(crtUv, 0.001, 0.999);

    float chroma = 0.004 * inten;
    float r = texture2D(uTexSampler, clamp(safeUv + vec2(chroma, 0.0), 0.001, 0.999)).r;
    vec4 center = texture2D(uTexSampler, safeUv);
    float b = texture2D(uTexSampler, clamp(safeUv - vec2(chroma, 0.0), 0.001, 0.999)).b;
    vec3 rgb = vec3(r, center.g, b);

    float lineDensity = mix(90.0, 260.0, clamp(uParam4, 0.0, 1.0));
    float scanline = 1.0 - (0.28 * inten * clamp(uParam4, 0.0, 1.0)) * (0.5 + 0.5 * sin(safeUv.y * lineDensity * 3.14159));
    float phosphor = 0.94 + 0.06 * sin(safeUv.x * 320.0);
    rgb = rgb * scanline * phosphor * inBounds;

    gl_FragColor = vec4(clamp(rgb, 0.0, 1.0), center.a);
}
