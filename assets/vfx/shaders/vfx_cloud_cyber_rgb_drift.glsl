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
    float t = uTime * (1.5 + uSpeed * 6.0);
    float baseAngle = clamp(uParam3, 0.0, 1.0) * 6.283185 + t;
    vec2 dir = vec2(cos(baseAngle), sin(baseAngle));

    float distCenter = length(uv - vec2(0.5));
    float split = (0.008 + 0.028 * distCenter) * clamp(uIntensity, 0.0, 1.0);

    vec4 orig = texture2D(uTexSampler, uv);
    float r = texture2D(uTexSampler, clamp(uv + dir * split, 0.001, 0.999)).r;
    float g = texture2D(uTexSampler, clamp(uv - dir * split * 0.25, 0.001, 0.999)).g;
    float b = texture2D(uTexSampler, clamp(uv - dir * split, 0.001, 0.999)).b;

    float scan = sin((uv.y * 180.0) + t * 5.0) * 0.5 + 0.5;
    float neonMix = clamp(uParam4, 0.0, 1.0) * 0.22 * clamp(uIntensity, 0.0, 1.0);
    vec3 cyber = vec3(r, g, b);
    cyber += vec3(0.05, 0.16, 0.24) * scan * neonMix;

    gl_FragColor = vec4(clamp(cyber, 0.0, 1.0), orig.a);
}
