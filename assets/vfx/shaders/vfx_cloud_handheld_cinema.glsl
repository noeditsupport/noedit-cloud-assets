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
    float smoothFactor = mix(1.4, 0.45, clamp(uParam4, 0.0, 1.0));
    float t = uTime * (0.9 + uSpeed * 3.2) * smoothFactor;
    float amp = 0.038 * clamp(uIntensity, 0.0, 1.0);
    float tiltMax = 0.045 * clamp(uParam3, 0.0, 1.0) * clamp(uIntensity, 0.0, 1.0);

    float dx = (sin(t * 1.13) + 0.42 * sin(t * 2.71 + 1.3) + 0.18 * cos(t * 4.3)) / 1.6;
    float dy = (cos(t * 0.91 + 0.4) + 0.38 * sin(t * 2.17 - 0.8) + 0.16 * sin(t * 3.9)) / 1.54;
    float angle = (sin(t * 0.77) + 0.35 * cos(t * 1.85)) * tiltMax;

    float zoom = 1.0 - (2.2 * amp + 1.6 * abs(tiltMax));
    vec2 p = (uv - vec2(0.5)) * zoom;
    p.x *= safeAspect;
    float c = cos(angle);
    float s = sin(angle);
    vec2 rotP = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
    rotP.x /= safeAspect;

    vec2 finalUv = clamp(rotP + vec2(0.5) + vec2(dx, dy) * amp, 0.001, 0.999);
    gl_FragColor = texture2D(uTexSampler, finalUv);
}
