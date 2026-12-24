#version 300 es
precision highp float;

const int PUFFS = 24;

uniform sampler2D lettering;
uniform vec2 viewport, mist;
uniform float density, clock;
out vec4 result;

NOISE

float inked(int line, vec2 p) {
  return texture(lettering, p * density / viewport)[line];
}

void main() {
  vec2 p = vec2(gl_FragCoord.x, viewport.y - gl_FragCoord.y) / density;
  vec2 curl = vec2(cloud(p * 0.0042 + vec2(3.1, clock * 0.1)), cloud(p * 0.0042 + vec2(17.7, -clock * 0.08))) - 0.5;
  vec2 wisp = vec2(cloud(p * 0.015 + curl * 2.0 + 9.0), cloud(p * 0.015 - curl * 2.0 + vec2(31.0, clock * 0.2))) - 0.5;
  float patchy = smoothstep(0.25, 0.75, cloud(p * 0.0045 + vec2(clock * 0.03, 5.0)));
  float seed = hash(gl_FragCoord.xy + clock);

  float light = 0.0;
  for (int line = 0; line < 2; line++) {
    float k = clamp(mist[line] * 1.4 - patchy * 0.4, 0.0, 1.0);
    if (k >= 1.0) continue;
    if (mist[line] <= 0.0) {
      light += inked(line, p);
      continue;
    }
    vec2 pull = (curl * 330.0 + wisp * 130.0 + vec2(0.0, 110.0)) * k * k;
    float soft = 16.0 * k + 26.0 * k * k;
    float ink = 0.0;
    for (int i = 0; i < PUFFS; i++) {
      float t = (float(i) + seed) / float(PUFFS);
      float spin = (float(i) + seed) * 2.39996;
      ink += inked(line, p + pull * (0.35 + 0.65 * t) + vec2(cos(spin), sin(spin)) * soft * sqrt(t));
    }
    light += ink / float(PUFFS) * pow(1.0 - k, 1.6) * (1.0 + 3.0 * k);
  }
  result = vec4(min(light, 1.0));
}
