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
    float t = uTime * (0.65 + uSpeed * 2.1);
    float maxAngle = 0.24 * inten * (0.4 + 0.6 * clamp(uParam3, 0.0, 1.0));
    float angle = sin(t) * maxAngle;
    float dolly = 1.0 - (0.14 * inten + 0.06 * inten * cos(t * 2.0));

    vec2 p = (uv - vec2(0.5)) * dolly;
    p.x *= safeAspect;
    float c = cos(angle);
    float s = sin(angle);
    vec2 r = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
    r.x /= safeAspect;
    vec2 fuv = clamp(r + vec2(0.5), 0.001, 0.999);

    vec4 tex = texture2D(uTexSampler, fuv);
    float dist = length((uv - vec2(0.5)) * vec2(safeAspect, 1.0));
    float vig = 1.0 - smoothstep(0.35, 0.95, dist) * 0.38 * clamp(uParam4, 0.0, 1.0) * inten;
    gl_FragColor = vec4(clamp(tex.rgb * vig, 0.0, 1.0), tex.a);
}
