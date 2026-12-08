precision mediump float;
varying vec2 vTexCoords;

uniform sampler2D uTexSampler;
uniform float uTime;
uniform float uIntensity;
uniform float uSpeed;
uniform float uParam3;
uniform float uParam4;
uniform float uAspectRatio;

float hash21(vec2 p) {
    return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void main() {
    vec2 uv = vTexCoords;
    vec4 baseCol = texture2D(uTexSampler, uv);
    if (uIntensity <= 0.001) {
        gl_FragColor = baseCol;
        return;
    }
    float inten = clamp(uIntensity, 0.0, 1.0);
    float fps = floor(uTime * (10.0 + uSpeed * 14.0));
    float flicker = 1.0 + (hash21(vec2(fps, 3.1)) - 0.5) * 0.14 * inten;

    vec2 jitterUv = clamp(uv + vec2(0.0, (hash21(vec2(fps, 9.2)) - 0.5) * 0.006 * inten), 0.001, 0.999);
    vec3 col = texture2D(uTexSampler, jitterUv).rgb;

    float fade = clamp(uParam4, 0.0, 1.0) * 0.14 * inten;
    vec3 warmTone = vec3(col.r * 1.08 + fade * 0.9, col.g * 1.02 + fade * 0.7, col.b * 0.88 + fade * 0.55);

    float grain = (hash21(uv * 240.0 + vec2(fps * 1.7, fps * 2.3)) - 0.5) * 0.24 * clamp(uParam3, 0.0, 1.0) * inten;
    vec3 film = clamp((warmTone + vec3(grain)) * flicker, 0.0, 1.0);

    vec2 frameDist = abs(uv - vec2(0.5)) * 2.0;
    float corner = smoothstep(0.76, 1.04, length(max(frameDist - vec2(0.52), 0.0)) * 1.85);
    film *= (1.0 - corner * 0.65 * inten);

    gl_FragColor = vec4(mix(baseCol.rgb, film, inten), baseCol.a);
}
