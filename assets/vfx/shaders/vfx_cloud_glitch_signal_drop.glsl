precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float hash11(float n) {
    return fract(sin(n * 91.3458) * 47453.5453);
}
void main() {
    vec2 uv = vTexCoords;
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float tick = floor(uTime * (4.0 + uSpeed * 12.0));
    float burst = step(0.58 - 0.20 * inten, hash11(tick));
    float rollY = fract(uv.y + burst * hash11(tick + 7.3) * 0.35 * inten);
    float jitterX = burst * (hash11(floor(uv.y * 24.0) + tick) - 0.5) * 0.07 * inten;

    vec2 p = clamp(vec2(uv.x + jitterX, rollY), 0.001, 0.999);
    float chroma = (0.008 + 0.022 * clamp(uParam3, 0.0, 1.0)) * inten * (0.35 + 0.65 * burst);
    float r = texture2D(uTexSampler, clamp(p + vec2(chroma, 0.0), 0.001, 0.999)).r;
    float g = texture2D(uTexSampler, p).g;
    float b = texture2D(uTexSampler, clamp(p - vec2(chroma, 0.0), 0.001, 0.999)).b;
    float a = texture2D(uTexSampler, p).a;

    float snow = (hash11(dot(uv, vec2(129.3, 417.1)) + uTime * 31.0) - 0.5) * 0.35 * clamp(uParam4, 0.0, 1.0) * burst * inten;
    vec3 col = clamp(vec3(r, g, b) + vec3(snow), 0.0, 1.0);
    gl_FragColor = vec4(col, a);
}
