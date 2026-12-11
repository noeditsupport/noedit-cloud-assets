precision mediump float;
varying vec2 vTexCoords;
uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float hashF(float x) {
    return fract(sin(x * 78.233) * 43758.5453);
}
void main() {
    vec2 uv = vTexCoords;
    vec4 base = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = base;
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float frame = floor(uTime * (10.0 + uSpeed * 18.0));
    float flicker = 1.0 + (hashF(frame) - 0.5) * 0.34 * inten;

    float luma = dot(base.rgb, vec3(0.299, 0.587, 0.114));
    vec3 sepia = vec3(luma * 1.08, luma * 0.94, luma * 0.74);
    vec3 toned = mix(base.rgb, sepia, clamp(uParam3, 0.0, 1.0) * inten * 0.85);

    float linePos = hashF(frame * 2.3 + 4.1);
    float dustLine = smoothstep(0.0035, 0.0, abs(uv.x - linePos)) * clamp(uParam4, 0.0, 1.0) * 0.25 * inten;
    float dist = length(uv - vec2(0.5));
    float vig = 1.0 - smoothstep(0.32, 0.85, dist) * 0.38 * inten;

    vec3 col = toned * flicker * vig - vec3(dustLine * 0.5);
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
