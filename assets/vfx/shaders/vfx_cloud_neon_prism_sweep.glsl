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
    float t = uTime * (0.55 + uSpeed * 1.9);
    float diag = (uv.x * 0.75 + uv.y * 0.65);
    float center = fract(t * 0.45) * 1.8 - 0.4;
    float width = 0.14 + 0.24 * clamp(uParam3, 0.0, 1.0);
    float band = exp(-pow((diag - center) / width, 2.0));

    vec2 shift = vec2(0.016, -0.010) * band * inten * (0.4 + 0.6 * clamp(uParam4, 0.0, 1.0));
    float r = texture2D(uTexSampler, clamp(uv + shift, 0.001, 0.999)).r;
    float g = texture2D(uTexSampler, uv).g;
    float b = texture2D(uTexSampler, clamp(uv - shift, 0.001, 0.999)).b;
    float a = texture2D(uTexSampler, uv).a;

    vec3 rainbow = 0.5 + 0.5 * cos(vec3(0.0, 2.094, 4.188) + (diag - center) * 9.0);
    vec3 col = vec3(r, g, b) + rainbow * band * 0.42 * inten;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), a);
}
