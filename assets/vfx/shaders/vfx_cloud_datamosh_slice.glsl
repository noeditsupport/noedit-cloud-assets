precision mediump float;
varying vec2 vTexCoords;

uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float hash12(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void main() {
    vec2 uv = vTexCoords;
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float rate = 4.0 + uSpeed * 18.0;
    float stepT = floor(uTime * rate);
    float burst = step(0.35, hash12(vec2(stepT, 1.37)));

    float bands = mix(10.0, 46.0, clamp(uParam3, 0.0, 1.0));
    float bandIdx = floor(uv.y * bands);
    float rBand = hash12(vec2(bandIdx, stepT));
    float activeBand = step(1.0 - 0.55 * clamp(uIntensity, 0.0, 1.0), rBand) * burst;

    float shift = (hash12(vec2(bandIdx + 7.0, stepT * 1.7)) - 0.5) * 0.18 * clamp(uIntensity, 0.0, 1.0) * activeBand;
    float chroma = 0.024 * clamp(uParam4, 0.0, 1.0) * clamp(uIntensity, 0.0, 1.0) * activeBand;

    vec2 baseUv = vec2(fract(uv.x + shift), uv.y);
    float r = texture2D(uTexSampler, clamp(baseUv + vec2(chroma, 0.0), 0.001, 0.999)).r;
    vec4 gCol = texture2D(uTexSampler, clamp(baseUv, 0.001, 0.999));
    float b = texture2D(uTexSampler, clamp(baseUv - vec2(chroma, 0.0), 0.001, 0.999)).b;

    gl_FragColor = vec4(r, gCol.g, b, gCol.a);
}
