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
    float freq = mix(6.0, 26.0, clamp(uParam3, 0.0, 1.0));
    float t = uTime * (1.8 + uSpeed * 6.5);

    float w1 = sin(uv.y * freq + t) + cos(uv.x * freq * 0.85 - t * 0.8);
    float w2 = cos((uv.x + uv.y) * freq * 0.7 + t * 1.15);
    vec2 offset = vec2(w1, w2) * 0.016 * inten;

    vec2 rUv = clamp(uv + offset, 0.001, 0.999);
    vec4 col = texture2D(uTexSampler, rUv);

    float specular = pow(clamp(0.5 + 0.5 * (w1 * 0.5), 0.0, 1.0), 6.0) * clamp(uParam4, 0.0, 1.0) * 0.28 * inten;
    gl_FragColor = vec4(clamp(col.rgb + vec3(specular * 0.85, specular * 0.95, specular), 0.0, 1.0), col.a);
}
