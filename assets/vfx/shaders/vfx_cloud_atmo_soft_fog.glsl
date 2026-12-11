precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float fogNoise(vec2 p) {
    return 0.5 + 0.25 * sin(p.x * 3.1 + sin(p.y * 2.3)) + 0.25 * cos(p.y * 3.7 - cos(p.x * 2.7));
}
void main() {
    vec2 uv = vTexCoords;
    vec4 base = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = base;
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float t = uTime * (0.25 + uSpeed * 1.1);
    float heightMask = smoothstep(0.95, 0.15 - 0.35 * clamp(uParam3, 0.0, 1.0), uv.y);

    float n1 = fogNoise(uv * 2.4 + vec2(t * 0.6, 0.0));
    float n2 = fogNoise(uv * 4.8 + vec2(-t * 0.4, 1.3));
    float mist = (n1 * 0.65 + n2 * 0.35) * heightMask * inten * 0.72;

    vec3 fogTint = mix(vec3(0.84, 0.90, 0.96), vec3(0.96, 0.92, 0.86), clamp(uParam4, 0.0, 1.0));
    vec3 col = mix(base.rgb, fogTint, clamp(mist, 0.0, 0.82));
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
