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
    float inten = clamp(uIntensity, 0.0, 1.0);
    float t = uTime * (1.2 + uSpeed * 4.0);
    float edgeDepth = mix(0.22, 0.62, clamp(uParam3, 0.0, 1.0));
    float flameGlow = clamp(uParam4, 0.0, 1.0);

    vec2 d = uv - vec2(0.5);
    float angle = atan(d.y, d.x);
    float wave = 0.06 * sin(angle * 4.0 + t) + 0.04 * cos(angle * 7.0 - t * 1.4);
    float dist = length(d) + wave;

    float burnBand = smoothstep(0.68 - edgeDepth * 0.55, 0.85, dist);
    float darkEdge = smoothstep(0.75 - edgeDepth * 0.35, 0.98, dist);

    vec3 fireCol = mix(vec3(0.95, 0.22, 0.05), vec3(1.0, 0.68, 0.16), flameGlow);
    vec3 burnt = baseCol.rgb * (1.0 - darkEdge * 0.65 * inten);
    vec3 result = 1.0 - (1.0 - burnt) * (1.0 - clamp(fireCol * burnBand * inten * (0.65 + 0.55 * flameGlow), 0.0, 0.92));

    gl_FragColor = vec4(clamp(result, 0.0, 1.0), baseCol.a);
}
