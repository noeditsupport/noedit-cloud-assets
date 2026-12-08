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
    float t = uTime * (0.5 + uSpeed * 2.2);
    float maxAngle = 0.22 * clamp(uIntensity, 0.0, 1.0);
    float angle = sin(t) * maxAngle;

    float safeZoom = mix(0.84, 0.68, clamp(uParam3, 0.0, 1.0) * clamp(uIntensity, 0.0, 1.0));
    vec2 p = (uv - vec2(0.5)) * safeZoom;
    p.x *= safeAspect;
    float c = cos(angle);
    float s = sin(angle);
    vec2 rp = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
    rp.x /= safeAspect;

    vec2 drift = vec2(cos(t * 0.7) * 0.015, sin(t * 0.5) * 0.012) * clamp(uIntensity, 0.0, 1.0);
    vec2 finalUv = clamp(rp + vec2(0.5) + drift, 0.001, 0.999);
    vec4 col = texture2D(uTexSampler, finalUv);

    float dist = length(uv - vec2(0.5));
    float vig = 1.0 - smoothstep(0.35, 0.82, dist) * clamp(uParam4, 0.0, 1.0) * 0.65;
    gl_FragColor = vec4(col.rgb * vig, col.a);
}
