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
    float lines = 120.0 + clamp(uParam3, 0.0, 1.0) * 180.0;
    float field = mod(floor(uTime * (15.0 + uSpeed * 25.0)), 2.0);
    float oddRow = mod(floor(uv.y * lines) + field, 2.0);
    float jitter = (oddRow - 0.5) * 0.012 * inten;

    vec2 p = clamp(vec2(uv.x + jitter, uv.y), 0.001, 0.999);
    vec4 tex = texture2D(uTexSampler, p);
    float darken = 1.0 - oddRow * 0.28 * clamp(uParam4, 0.0, 1.0) * inten;
    vec3 col = tex.rgb * darken;
    col.g *= 1.0 + 0.06 * inten;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), tex.a);
}
