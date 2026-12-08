precision mediump float;
varying vec2 vTexCoords;

uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float hashP(vec2 p) {
    return fract(sin(dot(p, vec2(91.3, 17.9))) * 43758.5453);
}

void main() {
    vec2 uv = vTexCoords;
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float frameIdx = floor(uTime * (8.0 + uSpeed * 16.0));
    float weaveY = sin(uTime * (6.0 + uSpeed * 18.0)) * 0.008 * inten + (hashP(vec2(frameIdx, 2.0)) - 0.5) * 0.007 * inten;
    float weaveX = (hashP(vec2(frameIdx, 5.0)) - 0.5) * 0.004 * inten;

    vec2 wUv = clamp(uv + vec2(weaveX, weaveY), 0.001, 0.999);
    vec4 col = texture2D(uTexSampler, wUv);

    float lamp = 1.0 + sin(uTime * 27.0) * 0.08 * clamp(uParam4, 0.0, 1.0) * inten;
    float scratchX = hashP(vec2(frameIdx * 0.5, 11.7));
    float scratchMask = smoothstep(0.0035, 0.0, abs(uv.x - scratchX)) * step(0.45, hashP(vec2(frameIdx, 19.3)));
    float scratchAmt = scratchMask * clamp(uParam3, 0.0, 1.0) * 0.55 * inten;

    vec3 rgb = clamp(col.rgb * lamp + vec3(scratchAmt), 0.0, 1.0);
    gl_FragColor = vec4(rgb, col.a);
}
