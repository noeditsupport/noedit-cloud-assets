precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float rnd2(vec2 p) {
    return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}
void main() {
    vec2 uv = vTexCoords;
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float tStep = floor(uTime * (5.0 + uSpeed * 14.0));
    float gridSize = mix(42.0, 12.0, clamp(uParam3, 0.0, 1.0) * inten);
    vec2 cell = floor(uv * gridSize);
    float cellRnd = rnd2(cell + vec2(tStep, tStep * 0.37));
    float mask = step(0.55 - 0.35 * inten, cellRnd);

    vec2 blockUv = (cell + vec2(0.5)) / gridSize;
    vec2 fuv = mix(uv, blockUv, mask);
    float ca = 0.018 * clamp(uParam4, 0.0, 1.0) * inten * mask;

    float r = texture2D(uTexSampler, clamp(fuv + vec2(ca, 0.0), 0.001, 0.999)).r;
    float g = texture2D(uTexSampler, clamp(fuv, 0.001, 0.999)).g;
    float b = texture2D(uTexSampler, clamp(fuv - vec2(ca, 0.0), 0.001, 0.999)).b;
    float a = texture2D(uTexSampler, uv).a;
    gl_FragColor = vec4(clamp(vec3(r, g, b), 0.0, 1.0), a);
}
