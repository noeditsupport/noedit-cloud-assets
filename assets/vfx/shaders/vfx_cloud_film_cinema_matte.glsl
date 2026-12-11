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
    vec4 base = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = base;
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float t = uTime * (0.6 + uSpeed * 2.0);
    float edgeDist = min(uv.y, 1.0 - uv.y);
    float wave = 0.04 * sin(uv.x * 8.0 + t);
    float burnMask = smoothstep(0.22 + 0.12 * clamp(uParam3, 0.0, 1.0) + wave, 0.0, edgeDist);

    vec3 lift = mix(base.rgb, base.rgb * 0.92 + vec3(0.04, 0.035, 0.025), 0.65 * inten);
    vec3 warmBurn = vec3(0.95, 0.42, 0.14) * burnMask * inten * 0.55;
    float vig = 1.0 - smoothstep(0.38, 0.88, length(uv - vec2(0.5))) * 0.35 * clamp(uParam4, 0.0, 1.0) * inten;

    vec3 col = lift * vig + warmBurn;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
