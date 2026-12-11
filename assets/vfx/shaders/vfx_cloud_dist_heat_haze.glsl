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
    float t = uTime * (2.0 + uSpeed * 6.0);
    float freq = 14.0 + clamp(uParam3, 0.0, 1.0) * 24.0;
    float amp = 0.018 * inten;

    float w1 = sin(uv.y * freq - t * 1.4) + 0.5 * cos(uv.x * (freq * 0.7) - t);
    float w2 = cos(uv.x * (freq * 0.85) + t * 1.1) * 0.6;
    vec2 dUv = clamp(uv + vec2(w1, w2) * amp, 0.001, 0.999);

    vec4 tex = texture2D(uTexSampler, dUv);
    float shimmer = max(0.0, w1) * 0.08 * clamp(uParam4, 0.0, 1.0) * inten;
    vec3 col = tex.rgb + vec3(shimmer * 1.1, shimmer * 0.65, shimmer * 0.2);
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), tex.a);
}
