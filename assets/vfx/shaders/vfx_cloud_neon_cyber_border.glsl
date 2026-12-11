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
    float t = uTime * (1.2 + uSpeed * 4.0);
    vec2 d = min(uv, vec2(1.0) - uv);
    float edgeDist = min(d.x, d.y);

    float thick = 0.015 + 0.045 * clamp(uParam3, 0.0, 1.0);
    float pulse = 0.8 + 0.2 * sin(t * 2.5);
    float core = smoothstep(thick * 0.45, 0.0, edgeDist);
    float glow = exp(-edgeDist / (thick * (0.9 + 0.8 * clamp(uParam4, 0.0, 1.0)))) * pulse;

    float ang = atan(uv.y - 0.5, uv.x - 0.5) + t;
    vec3 neon = 0.5 + 0.5 * cos(vec3(0.0, 2.094, 4.188) + ang);
    vec3 col = base.rgb + neon * (glow * 0.65 + core * 0.7) * inten;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
