precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float grainHash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
void main() {
    vec2 uv = vTexCoords;
    vec4 base = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = base;
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float frame = floor(uTime * (12.0 + uSpeed * 16.0));
    vec2 gUv = floor(uv * mix(320.0, 140.0, clamp(uParam4, 0.0, 1.0)));

    float nr = grainHash(gUv + vec2(frame * 1.1, 3.7)) - 0.5;
    float ng = grainHash(gUv + vec2(frame * 1.3, 11.2)) - 0.5;
    float nb = grainHash(gUv + vec2(frame * 1.7, 23.9)) - 0.5;
    float luma = dot(base.rgb, vec3(0.299, 0.587, 0.114));
    float midWeight = 0.45 + 0.55 * (4.0 * luma * (1.0 - luma));

    float scratchX = fract(grainHash(vec2(frame, 5.1)) * 7.3);
    float scratch = smoothstep(0.004, 0.0, abs(uv.x - scratchX)) * step(0.62, grainHash(vec2(frame, 17.0))) * clamp(uParam3, 0.0, 1.0) * 0.32 * inten;

    vec3 col = base.rgb + vec3(nr, ng, nb) * (0.28 * inten * midWeight) + vec3(scratch);
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
