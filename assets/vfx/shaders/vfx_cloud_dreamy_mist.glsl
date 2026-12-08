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
    float pulse = 0.9 + 0.1 * sin(uTime * (1.0 + uSpeed * 3.5));
    float spread = mix(0.006, 0.022, clamp(uParam3, 0.0, 1.0)) * pulse;
    float warmth = clamp(uParam4, 0.0, 1.0);

    vec3 glow = vec3(0.0);
    glow += texture2D(uTexSampler, clamp(uv + vec2(spread, 0.0), 0.001, 0.999)).rgb;
    glow += texture2D(uTexSampler, clamp(uv - vec2(spread, 0.0), 0.001, 0.999)).rgb;
    glow += texture2D(uTexSampler, clamp(uv + vec2(0.0, spread), 0.001, 0.999)).rgb;
    glow += texture2D(uTexSampler, clamp(uv - vec2(0.0, spread), 0.001, 0.999)).rgb;
    glow += texture2D(uTexSampler, clamp(uv + vec2(spread, spread) * 0.72, 0.001, 0.999)).rgb;
    glow += texture2D(uTexSampler, clamp(uv - vec2(spread, spread) * 0.72, 0.001, 0.999)).rgb;
    glow += texture2D(uTexSampler, clamp(uv + vec2(spread, -spread) * 0.72, 0.001, 0.999)).rgb;
    glow += texture2D(uTexSampler, clamp(uv + vec2(-spread, spread) * 0.72, 0.001, 0.999)).rgb;
    glow *= 0.125;

    float lum = dot(glow, vec3(0.299, 0.587, 0.114));
    float mask = smoothstep(0.28, 0.95, lum);
    vec3 mistTint = mix(vec3(0.95, 0.97, 1.05), vec3(1.08, 0.96, 0.86), warmth);
    vec3 bloomed = mix(baseCol.rgb, clamp(baseCol.rgb * 0.88 + glow * mistTint * (0.45 + 0.55 * mask), 0.0, 1.0), clamp(uIntensity, 0.0, 1.0));

    gl_FragColor = vec4(bloomed, baseCol.a);
}
