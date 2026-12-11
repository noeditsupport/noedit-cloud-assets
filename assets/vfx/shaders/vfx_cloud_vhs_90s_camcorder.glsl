precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float camRand(vec2 p) {
    return fract(sin(dot(p, vec2(91.7, 241.3))) * 43758.5453);
}
void main() {
    vec2 uv = vTexCoords;
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float frame = floor(uTime * (14.0 + uSpeed * 14.0));
    float ca = 0.0055 * inten * (0.6 + 0.8 * clamp(uParam3, 0.0, 1.0));

    float r = texture2D(uTexSampler, clamp(uv + vec2(ca, 0.0), 0.001, 0.999)).r;
    float g = texture2D(uTexSampler, uv).g;
    float b = texture2D(uTexSampler, clamp(uv - vec2(ca, 0.002 * inten), 0.001, 0.999)).b;
    float a = texture2D(uTexSampler, uv).a;

    float noise = (camRand(floor(uv * 220.0) + vec2(frame, frame * 0.5)) - 0.5) * 0.16 * inten;
    float autoExp = 1.0 + 0.06 * sin(uTime * (1.2 + uSpeed * 2.5)) * inten;
    vec3 col = vec3(r, g, b) * autoExp;
    col = mix(col, col * vec3(0.95, 1.02, 1.05) + vec3(0.02, 0.03, 0.06) * clamp(uParam4, 0.0, 1.0), inten * 0.7);
    col += vec3(noise);
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), a);
}
