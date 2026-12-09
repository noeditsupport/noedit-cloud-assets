precision highp float;
varying vec2 vUv;

uniform sampler2D uTexA;
uniform sampler2D uTexB;
uniform float uProgress;
uniform float uAspect;
uniform float uTime;
uniform float uIntensity;
uniform float uDirection;

vec3 sampleA(vec2 uv) {
    return texture2D(uTexA, clamp(uv, 0.0, 1.0)).rgb;
}

vec3 sampleB(vec2 uv) {
    return texture2D(uTexB, clamp(uv, 0.0, 1.0)).rgb;
}

float hash21(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void main() {
    float p = clamp(uProgress, 0.0, 1.0);
    float aspect = max(uAspect, 0.25);
    float inten = clamp(uIntensity, 0.2, 2.0);
    float peak = sin(p * 3.14159265);

    float cellsY = mix(72.0, max(7.0, 12.0 / inten), pow(peak, 0.75));
    vec2 grid = vec2(max(6.0, cellsY * aspect), cellsY);
    vec2 cellId = floor(vUv * grid);
    vec2 cellUv = (cellId + 0.5) / grid;

    float cellRnd = hash21(cellId);
    vec3 colA = sampleA(mix(vUv, cellUv, peak));
    vec3 colB = sampleB(mix(vUv, cellUv, peak));

    float cellMix = smoothstep(cellRnd * 0.65, cellRnd * 0.65 + 0.35, p);
    vec3 color = mix(colA, colB, cellMix);

    vec2 f = fract(vUv * grid);
    float border = smoothstep(0.45, 0.5, max(abs(f.x - 0.5), abs(f.y - 0.5)));
    color = mix(color, color * 1.25 + vec3(0.06), border * peak * 0.35);
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
