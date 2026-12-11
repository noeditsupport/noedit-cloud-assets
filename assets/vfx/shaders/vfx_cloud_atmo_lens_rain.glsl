precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float dropHash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
void main() {
    vec2 uv = vTexCoords;
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float safeAspect = max(uAspectRatio, 0.0001);
    float inten = clamp(uIntensity, 0.0, 1.0);
    float grid = mix(6.0, 13.0, clamp(uParam3, 0.0, 1.0));
    vec2 st = vec2(uv.x * safeAspect, uv.y) * grid;
    float t = uTime * (0.6 + uSpeed * 2.2);

    vec2 cell = floor(st);
    float colSeed = dropHash(vec2(cell.x, 1.3));
    float fall = t * (0.6 + 0.8 * colSeed) + colSeed * 6.28;
    vec2 shifted = vec2(st.x, st.y + fall);
    vec2 id = floor(shifted);
    vec2 f = fract(shifted) - vec2(0.5);

    float exists = step(0.42, dropHash(id));
    vec2 center = (vec2(dropHash(id + vec2(2.3, 4.1)), dropHash(id + vec2(7.1, 1.9))) - vec2(0.5)) * 0.45;
    vec2 delta = (f - center) * vec2(1.15, 0.82);
    float d = length(delta);
    float mask = smoothstep(0.24, 0.06, d) * exists * inten;

    vec2 refrUv = clamp(uv - delta * (0.045 * mask * (0.5 + clamp(uParam4, 0.0, 1.0))), 0.001, 0.999);
    vec4 tex = texture2D(uTexSampler, refrUv);
    float spec = smoothstep(0.11, 0.02, length(delta - vec2(-0.05, 0.07))) * mask * 0.42;
    gl_FragColor = vec4(clamp(tex.rgb + vec3(spec), 0.0, 1.0), tex.a);
}
