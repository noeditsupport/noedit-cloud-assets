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
    vec4 orig = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = orig;
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float safeAspect = max(uAspectRatio, 0.0001);
    float segments = floor(mix(4.0, 12.0, clamp(uParam3, 0.0, 1.0)));
    float zoom = mix(0.85, 1.45, clamp(uParam4, 0.0, 1.0));
    float rot = uTime * (0.4 + uSpeed * 2.2);

    vec2 p = (uv - vec2(0.5));
    p.x *= safeAspect;
    float r = length(p) / max(zoom, 0.1);
    float a = atan(p.y, p.x) + rot;

    float sector = 6.2831853 / max(segments, 2.0);
    a = mod(a, sector);
    a = abs(a - sector * 0.5);

    vec2 kUv = vec2(cos(a), sin(a)) * r;
    kUv.x /= safeAspect;
    kUv = clamp(kUv + vec2(0.5), 0.001, 0.999);

    vec4 kaleidoCol = texture2D(uTexSampler, kUv);
    gl_FragColor = mix(orig, kaleidoCol, inten);
}
