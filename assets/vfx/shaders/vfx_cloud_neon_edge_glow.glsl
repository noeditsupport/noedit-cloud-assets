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
    float safeAspect = max(uAspectRatio, 0.0001);
    float inten = clamp(uIntensity, 0.0, 1.0);
    vec2 stepUv = vec2(1.0 / safeAspect, 1.0) * (0.003 + 0.004 * clamp(uParam3, 0.0, 1.0));

    vec3 lumW = vec3(0.299, 0.587, 0.114);
    float lL = dot(texture2D(uTexSampler, clamp(uv - vec2(stepUv.x, 0.0), 0.001, 0.999)).rgb, lumW);
    float lR = dot(texture2D(uTexSampler, clamp(uv + vec2(stepUv.x, 0.0), 0.001, 0.999)).rgb, lumW);
    float lU = dot(texture2D(uTexSampler, clamp(uv + vec2(0.0, stepUv.y), 0.001, 0.999)).rgb, lumW);
    float lD = dot(texture2D(uTexSampler, clamp(uv - vec2(0.0, stepUv.y), 0.001, 0.999)).rgb, lumW);

    float edge = clamp(length(vec2(lR - lL, lU - lD)) * 3.6, 0.0, 1.0);
    float t = uTime * (1.2 + uSpeed * 3.6);
    vec3 neon = 0.5 + 0.5 * cos(vec3(0.0, 2.094, 4.188) + t + uv.x * 3.0 + uv.y * 2.0);
    vec3 darkened = base.rgb * (1.0 - 0.35 * clamp(uParam4, 0.0, 1.0) * inten);
    vec3 col = darkened + neon * edge * inten * 1.35;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
