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
    float safeAspect = max(uAspectRatio, 0.0001);
    float inten = clamp(uIntensity, 0.0, 1.0);
    float t = uTime * (0.7 + uSpeed * 2.4);
    float orbitAmp = 0.032 * inten;
    float tiltAmp = 0.055 * clamp(uParam3, 0.0, 1.0) * inten;
    float breathAmp = 0.035 * clamp(uParam4, 0.0, 1.0) * inten;

    vec2 offset = vec2(sin(t), cos(t * 1.3 + 0.6)) * orbitAmp;
    float angle = sin(t * 0.85) * tiltAmp;
    float zoom = 1.0 - (2.2 * orbitAmp + 1.5 * abs(tiltAmp) + breathAmp * (0.5 + 0.5 * sin(t * 1.1)));

    vec2 p = (uv - vec2(0.5)) * zoom;
    p.x *= safeAspect;
    float c = cos(angle);
    float s = sin(angle);
    vec2 r = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
    r.x /= safeAspect;

    vec2 fuv = clamp(r + vec2(0.5) + offset, 0.001, 0.999);
    gl_FragColor = texture2D(uTexSampler, fuv);
}
