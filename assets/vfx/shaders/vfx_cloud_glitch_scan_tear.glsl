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
    float inten = clamp(uIntensity, 0.0, 1.0);
    float stepT = floor(uTime * (6.0 + uSpeed * 18.0));
    float bands = 14.0 + clamp(uParam3, 0.0, 1.0) * 32.0;
    float row = floor(uv.y * bands);
    float rnd = hash12(vec2(row, stepT));
    float active = step(0.66 - 0.25 * inten, rnd);
    float shift = (hash12(vec2(row + 19.0, stepT)) - 0.5) * 0.14 * inten * active;

    vec2 tuv = clamp(vec2(uv.x + shift, uv.y), 0.001, 0.999);
    float split = 0.015 * inten * active;
    float r = texture2D(uTexSampler, clamp(tuv + vec2(split, 0.0), 0.001, 0.999)).r;
    float g = texture2D(uTexSampler, tuv).g;
    float b = texture2D(uTexSampler, clamp(tuv - vec2(split, 0.0), 0.001, 0.999)).b;
    float a = texture2D(uTexSampler, tuv).a;

    float scan = sin(uv.y * 420.0 + uTime * 25.0) * 0.09 * clamp(uParam4, 0.0, 1.0) * inten;
    vec3 col = clamp(vec3(r, g, b) + vec3(scan + 0.08 * active * clamp(uParam4, 0.0, 1.0)), 0.0, 1.0);
    gl_FragColor = vec4(col, a);
}
