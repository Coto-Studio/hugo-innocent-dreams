#version 300 es
precision highp float;

flat in vec4 pigment, shape;
flat in float pixel;
in vec2 local;
out vec4 result;

void main() {
  float u = local.x / shape.x, u2 = u * u;
  float slope = 2.0 * shape.y * u / shape.x;
  float distance = abs(local.y + shape.y * u2) / sqrt(1.0 + slope * slope);
  float width = shape.z * (1.0 - u2) * (1.0 + 0.6 * u2);
  float feather = max(0.7 * shape.z, pixel);
  float edge = smoothstep(0.0, 1.0, (width - distance - 0.35 * shape.z) / feather + 0.5);
  result = pigment * edge * shape.w;
}
