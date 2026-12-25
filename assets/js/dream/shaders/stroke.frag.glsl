#version 300 es
precision highp float;

flat in vec4 pigment, shape;
flat in float pixel, seed;
in vec2 local, paper;
uniform sampler2D grain;
out vec4 result;

const float PAPER = 340.0;
const vec2 BRISTLES = vec2(7000.0, 330.0);
const float TOOTH = 0.062;
const float HAIRS = 0.05;
const float CRUMBLE = 1.6;

void main() {
  float u = local.x / shape.x, u2 = u * u;
  float slope = 2.0 * shape.y * u / shape.x;
  float distance = abs(local.y + shape.y * u2) / sqrt(1.0 + slope * slope);
  float width = shape.z * (1.0 - u2) * (1.0 + 0.6 * u2);
  float tooth = texture(grain, paper / PAPER).r - 0.5;
  float hairs = texture(grain, local / BRISTLES + seed).r - 0.5;
  float feather = max(0.7 * shape.z, pixel);
  float edge = smoothstep(0.0, 1.0, (width - distance - 0.35 * shape.z + tooth * CRUMBLE) / feather + 0.5);
  float rough = tooth * TOOTH + hairs * HAIRS * smoothstep(1.5, 5.0, shape.z);
  result = vec4(max(pigment.rgb + rough * pigment.a, 0.0), pigment.a) * edge * shape.w;
}
