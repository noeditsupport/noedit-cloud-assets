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
    float rad = (0.006 + 0.020 * clamp(uParam3, 0.0, 1.0)) * (0.85 + 0.15 * sin(uTime * (1.2 + uSpeed * 3.0)));
    float thresh = mix(0.75, 0.35, clamp(uParam4, 0.0, 1.0));
    vec2 aspectScale = vec2(1.0 / safeAspect, 1.0);

    vec3 acc = vec3(0.0);
    vec2 o0 = vec2(1.0, 0.0) * rad * aspectScale;
    vec2 o1 = vec2(0.0, 1.0) * rad * aspectScale;
    vec2 o2 = vec2(0.707, 0.707) * rad * aspectScale;
    vec2 o3 = vec2(-0.707, 0.707) * rad * aspectScale;

    vec3 s0 = texture2D(uTexSampler, clamp(uv + o0, 0.001, 0.999)).rgb;
    vec3 s1 = texture2D(uTexSampler, clamp(uv - o0, 0.001, 0.999)).rgb;
    vec3 s2 = texture2D(uTexSampler, clamp(uv + o1, 0.001, 0.999)).rgb;
    vec3 s3 = texture2D(uTexSampler, clamp(uv - o1, 0.001, 0.999)).rgb;
    vec3 s4 = texture2D(uTexSampler, clamp(uv + o2, 0.001, 0.999)).rgb;
    vec3 s5 = texture2D(uTexSampler, clamp(uv - o2, 0.001, 0.999)).rgb;
    vec3 s6 = texture2D(uTexSampler, clamp(uv + o3, 0.001, 0.999)).rgb;
    vec3 s7 = texture2D(uTexSampler, clamp(uv - o3, 0.001, 0.999)).rgb;

    vec3 lumW = vec3(0.299, 0.587, 0.114);
    acc += s0 * smoothstep(thresh, thresh + 0.25, dot(s0, lumW));
    acc += s1 * smoothstep(thresh, thresh + 0.25, dot(s1, lumW));
    acc += s2 * smoothstep(thresh, thresh + 0.25, dot(s2, lumW));
    acc += s3 * smoothstep(thresh, thresh + 0.25, dot(s3, lumW));
    acc += s4 * smoothstep(thresh, thresh + 0.25, dot(s4, lumW));
    acc += s5 * smoothstep(thresh, thresh + 0.25, dot(s5, lumW));
    acc += s6 * smoothstep(thresh, thresh + 0.25, dot(s6, lumW));
    acc += s7 * smoothstep(thresh, thresh + 0.25, dot(s7, lumW));
    acc *= 0.125;

    vec3 halationTint = vec3(1.15, 0.62, 0.36);
    vec3 col = base.rgb + acc * halationTint * inten * 1.45;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
