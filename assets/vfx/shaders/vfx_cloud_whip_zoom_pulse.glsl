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
    float freq = 1.0 + uSpeed * 3.5;
    float phase = fract(uTime * freq);
    float sharpness = mix(1.6, 5.5, clamp(uParam4, 0.0, 1.0));
    float pulse = pow(sin(phase * 3.14159265), sharpness);
    float zoomAmt = pulse * 0.24 * clamp(uIntensity, 0.0, 1.0);

    vec2 centered = uv - vec2(0.5);
    vec2 zoomedUv = centered * (1.0 - zoomAmt) + vec2(0.5);
    float blurStrength = pulse * 0.035 * clamp(uParam3, 0.0, 1.0) * clamp(uIntensity, 0.0, 1.0);

    vec4 acc = vec4(0.0);
    float totalW = 0.0;
    for (int i = 0; i < 6; i++) {
        float fi = float(i) / 5.0;
        vec2 sampleUv = clamp(mix(zoomedUv, uv, fi * blurStrength * 8.0), 0.001, 0.999);
        float w = 1.0 - fi * 0.55;
        acc += texture2D(uTexSampler, sampleUv) * w;
        totalW += w;
    }
    gl_FragColor = acc / max(totalW, 0.0001);
}
