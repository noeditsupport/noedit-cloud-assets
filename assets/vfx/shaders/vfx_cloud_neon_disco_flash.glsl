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
    if (uIntensity <= 0.001) {
        gl_FragColor = texture2D(uTexSampler, uv);
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float beatRate = 1.6 + uSpeed * 4.5;
    float idx = floor(uTime * beatRate);
    float pulse = exp(-fract(uTime * beatRate) * 4.5);

    float zoom = 1.0 - 0.055 * pulse * clamp(uParam4, 0.0, 1.0) * inten;
    vec2 p = clamp((uv - vec2(0.5)) * zoom + vec2(0.5), 0.001, 0.999);
    vec4 base = texture2D(uTexSampler, p);

    vec3 neon = 0.5 + 0.5 * cos(vec3(0.0, 2.094, 4.188) + idx * 1.57 + uv.x * 1.8);
    float strength = (0.28 + 0.45 * pulse) * inten * (0.4 + 0.6 * clamp(uParam3, 0.0, 1.0));
    vec3 col = 1.0 - (1.0 - base.rgb) * (1.0 - neon * strength);
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
