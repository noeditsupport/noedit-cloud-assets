precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float rewRand(vec2 p) {
    return fract(sin(dot(p, vec2(43.1, 193.7))) * 43758.5453);
}
void main() {
    vec2 uv = vTexCoords;
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float t = uTime * (2.5 + uSpeed * 7.0);
    float b1 = smoothstep(0.055, 0.0, abs(fract(uv.y - t * 0.6) - 0.25));
    float b2 = smoothstep(0.045, 0.0, abs(fract(uv.y - t * 0.9) - 0.72));
    float band = max(b1, b2) * inten;

    float tear = (rewRand(vec2(floor(uv.y * 40.0), floor(t * 8.0))) - 0.5) * 0.09 * band * (0.5 + clamp(uParam3, 0.0, 1.0));
    vec2 p = clamp(vec2(uv.x + tear, uv.y), 0.001, 0.999);
    vec4 tex = texture2D(uTexSampler, p);

    float staticLine = rewRand(floor(uv * vec2(200.0, 90.0)) + vec2(floor(t * 16.0))) * band * 0.75 * clamp(uParam4, 0.0, 1.0);
    vec3 col = mix(tex.rgb, vec3(dot(tex.rgb, vec3(0.3, 0.59, 0.11))), band * 0.4) + vec3(staticLine);
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), tex.a);
}
