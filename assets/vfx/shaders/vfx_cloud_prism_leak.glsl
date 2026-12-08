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
    vec4 baseCol = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = baseCol;
        return;
    }
    float t = uTime * (0.6 + uSpeed * 2.4);
    float warmth = clamp(uParam3, 0.0, 1.0);
    float radius = mix(0.28, 0.78, clamp(uParam4, 0.0, 1.0));

    vec2 c1 = vec2(0.18 + 0.64 * (0.5 + 0.5 * sin(t)), 0.25 + 0.5 * (0.5 + 0.5 * cos(t * 0.73)));
    vec2 c2 = vec2(0.82 - 0.64 * (0.5 + 0.5 * cos(t * 0.88)), 0.72 - 0.48 * (0.5 + 0.5 * sin(t * 0.61)));

    float g1 = exp(-dot(uv - c1, uv - c1) / max(radius * radius * 0.35, 0.01));
    float g2 = exp(-dot(uv - c2, uv - c2) / max(radius * radius * 0.42, 0.01));

    vec3 col1 = mix(vec3(0.42, 0.20, 0.95), vec3(1.0, 0.46, 0.14), warmth);
    vec3 col2 = mix(vec3(0.12, 0.75, 0.95), vec3(1.0, 0.78, 0.28), warmth);

    vec3 leak = (col1 * g1 + col2 * g2) * clamp(uIntensity, 0.0, 1.0) * 0.85;
    vec3 screened = 1.0 - (1.0 - baseCol.rgb) * (1.0 - clamp(leak, 0.0, 0.9));
    gl_FragColor = vec4(clamp(screened, 0.0, 1.0), baseCol.a);
}
