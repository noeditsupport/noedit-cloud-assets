precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float vhsHash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
void main() {
    vec2 uv = vTexCoords;
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float t = uTime * (0.35 + uSpeed * 1.4);
    float barY = fract(1.0 - t * 0.45);
    float barW = 0.04 + 0.09 * clamp(uParam3, 0.0, 1.0);
    float inBar = smoothstep(barW, 0.0, abs(uv.y - barY));
    float bottomHead = smoothstep(0.06, 0.0, uv.y) * 0.7;
    float track = max(inBar, bottomHead) * inten;

    float wave = sin(uv.y * 120.0 + uTime * 30.0) * 0.045 * track;
    vec2 p = clamp(vec2(uv.x + wave, uv.y), 0.001, 0.999);
    float ca = 0.006 * inten + 0.014 * track;
    float r = texture2D(uTexSampler, clamp(p + vec2(ca, 0.0), 0.001, 0.999)).r;
    float g = texture2D(uTexSampler, p).g;
    float b = texture2D(uTexSampler, clamp(p - vec2(ca, 0.0), 0.001, 0.999)).b;
    float a = texture2D(uTexSampler, p).a;

    float snow = vhsHash(floor(uv * vec2(180.0, 260.0)) + vec2(floor(uTime * 24.0))) * 0.55 * track * clamp(uParam4, 0.0, 1.0);
    gl_FragColor = vec4(clamp(vec3(r, g, b) + vec3(snow), 0.0, 1.0), a);
}
