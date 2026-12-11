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
    float t = uTime * (1.0 + uSpeed * 3.5);
    float sharpness = mix(18.0, 55.0, clamp(uParam3, 0.0, 1.0));

    vec2 p1 = uv - vec2(0.15, 1.05);
    vec2 p2 = uv - vec2(0.85, 1.05);
    vec2 p3 = uv - vec2(0.50, 1.08);

    float a1 = atan(p1.y, p1.x) + sin(t * 1.1) * 0.55;
    float a2 = atan(p2.y, p2.x) + cos(t * 1.3) * 0.55;
    float a3 = atan(p3.y, p3.x) + sin(t * 0.8 + 1.2) * 0.45;

    float beam1 = exp(-abs(sin(a1 * 3.0)) * sharpness);
    float beam2 = exp(-abs(sin(a2 * 3.0)) * sharpness);
    float beam3 = exp(-abs(sin(a3 * 2.0)) * sharpness);
    float pulse = 0.65 + 0.35 * sin(t * 3.0);

    vec3 c1 = vec3(0.08, 0.92, 1.0) * beam1;
    vec3 c2 = vec3(1.0, 0.16, 0.78) * beam2;
    vec3 c3 = vec3(0.55, 0.25, 1.0) * beam3 * clamp(uParam4, 0.0, 1.0);
    vec3 col = base.rgb + (c1 + c2 + c3) * pulse * inten * 0.75;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
