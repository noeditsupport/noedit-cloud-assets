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
    float threshold = mix(0.88, 0.35, clamp(uParam3, 0.0, 1.0));
    float spread = mix(0.03, 0.22, clamp(uParam4, 0.0, 1.0));
    float shimmer = 0.85 + 0.15 * sin(uTime * (2.0 + uSpeed * 8.0) + uv.y * 6.0);

    vec3 streak = vec3(0.0);
    float wSum = 0.0;
    for (int i = -4; i <= 4; i++) {
        float fi = float(i) / 4.0;
        vec2 sUv = clamp(uv + vec2(fi * spread, 0.0), 0.001, 0.999);
        vec3 sCol = texture2D(uTexSampler, sUv).rgb;
        float lum = dot(sCol, vec3(0.299, 0.587, 0.114));
        float hi = smoothstep(threshold, 1.0, lum);
        float w = 1.0 - abs(fi) * 0.72;
        streak += sCol * hi * w;
        wSum += w;
    }
    streak /= max(wSum, 0.0001);
    vec3 flareTint = vec3(0.45, 0.78, 1.25);
    vec3 added = streak * flareTint * clamp(uIntensity, 0.0, 1.0) * 1.45 * shimmer;
    vec3 result = 1.0 - (1.0 - baseCol.rgb) * (1.0 - clamp(added, 0.0, 0.92));

    gl_FragColor = vec4(clamp(result, 0.0, 1.0), baseCol.a);
}
