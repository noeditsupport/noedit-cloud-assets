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
    float rate = 1.2 + uSpeed * 3.0;
    float phase = fract(uTime * rate);
    float kick = exp(-phase * 6.5) * inten;

    float zoom = 1.0 - 0.13 * kick;
    float jitterAmt = 0.014 * clamp(uParam4, 0.0, 1.0) * kick;
    vec2 jitter = vec2(sin(uTime * 47.0), cos(uTime * 53.0)) * jitterAmt;
    vec2 baseUv = clamp((uv - vec2(0.5)) * zoom + vec2(0.5) + jitter, 0.001, 0.999);

    vec2 dir = (baseUv - vec2(0.5)) * (0.022 * clamp(uParam3, 0.0, 1.0) * kick);
    float r = texture2D(uTexSampler, clamp(baseUv + dir, 0.001, 0.999)).r;
    float g = texture2D(uTexSampler, baseUv).g;
    float b = texture2D(uTexSampler, clamp(baseUv - dir, 0.001, 0.999)).b;
    float a = texture2D(uTexSampler, baseUv).a;
    vec3 col = clamp(vec3(r, g, b) * (1.0 + 0.12 * kick), 0.0, 1.0);
    gl_FragColor = vec4(col, a);
}
