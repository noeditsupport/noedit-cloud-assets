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
    float t = uTime * (0.45 + uSpeed * 1.4);
    vec2 srcPos = vec2(0.08 + 0.25 * clamp(uParam3, 0.0, 1.0), 1.05);
    vec2 d = uv - srcPos;
    float dist = length(d);
    float ang = atan(d.y, d.x);

    float rays = 0.5 + 0.5 * sin(ang * 14.0 + t * 0.9) * cos(ang * 7.0 - t * 0.5);
    rays = pow(clamp(rays, 0.0, 1.0), 1.8);
    float falloff = smoothstep(1.35, 0.05, dist);
    float beam = rays * falloff * inten * 0.62;

    vec3 sunCol = mix(vec3(1.0, 0.92, 0.72), vec3(1.0, 0.72, 0.34), clamp(uParam4, 0.0, 1.0));
    vec3 screened = 1.0 - (1.0 - base.rgb) * (1.0 - clamp(sunCol * beam, 0.0, 1.0));
    gl_FragColor = vec4(clamp(screened, 0.0, 1.0), base.a);
}
