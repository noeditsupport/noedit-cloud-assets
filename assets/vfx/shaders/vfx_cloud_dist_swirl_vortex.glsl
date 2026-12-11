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
    float t = uTime * (0.8 + uSpeed * 2.8);

    vec2 p = uv - vec2(0.5);
    p.x *= safeAspect;
    float dist = length(p);
    float radius = 0.25 + 0.45 * clamp(uParam3, 0.0, 1.0);
    float twist = exp(-dist * dist / (radius * radius * 0.55)) * inten * (1.8 * sin(t) + 0.9 * clamp(uParam4, 0.0, 1.0));

    float c = cos(twist);
    float s = sin(twist);
    vec2 rp = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
    rp.x /= safeAspect;

    vec2 fuv = clamp(rp + vec2(0.5), 0.001, 0.999);
    gl_FragColor = texture2D(uTexSampler, fuv);
}
