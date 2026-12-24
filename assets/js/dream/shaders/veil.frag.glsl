#version 300 es
precision highp float;

const float GRAIN = 0.1;

uniform vec4 memory;
uniform vec3 frame;
uniform vec2 viewport;
uniform float density, clock, closing;
out vec4 result;

NOISE

float remembered(vec2 p) {
  vec2 from = p - memory.xy;
  float far = length(from / memory.zw);
  float turn = 2.2 * exp(-far) + clock;
  vec2 q = mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * from / density;
  vec2 curl = vec2(cloud(q * 0.006 + 3.1), cloud(q * 0.006 + 17.7)) - 0.5;
  float smoke = cloud(q * 0.008 + curl * 2.6 + 9.0) - 0.5;
  float edge = far + smoke * 1.1 * smoothstep(0.1, 0.5, closing);
  return (1.0 - smoothstep(0.55, 1.15, edge)) * (1.0 - smoothstep(0.84, 1.0, closing));
}

void main() {
  vec2 p = vec2(gl_FragCoord.x, viewport.y - gl_FragCoord.y);
  vec2 paper = (p - frame.xy) / frame.z;
  float light = 1.0 - GRAIN * (tooth(paper * 0.55) * 0.6 + tooth(paper * 0.21 + 40.0) * 0.4);
  if (closing > 0.0) light *= remembered(p);
  result = vec4(0.0, 0.0, 0.0, 1.0 - light);
}
