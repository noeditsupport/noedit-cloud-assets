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
    float drift = (0.008 + 0.022 * clamp(uParam3, 0.0, 1.0)) * inten * (0.85 + 0.15 * sin(uTime * (2.0 + uSpeed * 5.0)));

    vec3 c1 = texture2D(uTexSampler, clamp(uv - vec2(drift * 0.5, 0.0), 0.001, 0.999)).rgb;
    vec3 c2 = texture2D(uTexSampler, clamp(uv - vec2(drift, 0.0), 0.001, 0.999)).rgb;
    vec3 c3 = texture2D(uTexSampler, clamp(uv + vec2(drift * 0.5, 0.0), 0.001, 0.999)).rgb;
    vec3 c4 = texture2D(uTexSampler, clamp(uv + vec2(drift, 0.0), 0.001, 0.999)).rgb;

    vec3 smeared = (base.rgb + c1 + c2 + c3 + c4) * 0.2;
    float baseLuma = dot(base.rgb, vec3(0.299, 0.587, 0.114));
    float smLuma = dot(smeared, vec3(0.299, 0.587, 0.114));
    vec3 chroma = (smeared - vec3(smLuma)) * (1.0 + 0.45 * clamp(uParam4, 0.0, 1.0) * inten);
    vec3 col = mix(base.rgb, vec3(baseLuma) + chroma, inten);
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
