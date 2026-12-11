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
    float rate = 1.5 + uSpeed * 5.0;
    float p = fract(uTime * rate);
    float decay = mix(4.0, 11.0, clamp(uParam4, 0.0, 1.0));
    float flash = exp(-p * decay) * inten;

    vec3 tint = mix(vec3(0.85, 0.93, 1.0), vec3(1.0, 0.90, 0.76), clamp(uParam3, 0.0, 1.0));
    vec3 pushed = (base.rgb - vec3(0.5)) * (1.0 + 0.22 * flash) + vec3(0.5);
    vec3 col = pushed + tint * flash * 0.42;
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), base.a);
}
