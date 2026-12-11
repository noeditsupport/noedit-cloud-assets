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
    float t = uTime * (0.7 + uSpeed * 2.2);
    float axis = 0.5 + (clamp(uParam3, 0.0, 1.0) - 0.5) * 0.25 + sin(t) * 0.04 * inten;
    float verticalMode = step(0.55, clamp(uParam4, 0.0, 1.0));

    vec2 mUv = uv;
    if (verticalMode < 0.5) {
        mUv.x = axis - abs(uv.x - axis);
    } else {
        mUv.y = axis - abs(uv.y - axis);
    }
    float pulse = 1.0 - 0.04 * inten * (0.5 + 0.5 * sin(t * 2.0));
    mUv = clamp((mUv - vec2(0.5)) * pulse + vec2(0.5), 0.001, 0.999);
    vec2 finalUv = mix(uv, mUv, smoothstep(0.0, 0.35, inten));
    gl_FragColor = texture2D(uTexSampler, clamp(finalUv, 0.001, 0.999));
}
