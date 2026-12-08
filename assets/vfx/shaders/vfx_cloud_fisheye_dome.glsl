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
    float safeAspect = max(uAspectRatio, 0.0001);
    float pulse = 1.0 + 0.14 * sin(uTime * (1.2 + uSpeed * 4.5)) * inten;
    float dome = mix(0.25, 1.25, clamp(uParam3, 0.0, 1.0)) * inten * pulse;

    vec2 p = uv * 2.0 - 1.0;
    p.x *= safeAspect;
    float r = length(p);
    float factor = 1.0 / (1.0 + dome * r * r);
    vec2 dp = p * factor;
    dp.x /= safeAspect;
    vec2 fishUv = clamp(dp * 0.5 + 0.5, 0.001, 0.999);

    float ca = 0.014 * clamp(uParam4, 0.0, 1.0) * inten * r;
    vec2 dir = normalize(p + vec2(0.0001));
    float red = texture2D(uTexSampler, clamp(fishUv + dir * ca, 0.001, 0.999)).r;
    vec4 mid = texture2D(uTexSampler, fishUv);
    float blu = texture2D(uTexSampler, clamp(fishUv - dir * ca, 0.001, 0.999)).b;

    gl_FragColor = vec4(red, mid.g, blu, mid.a);
}
