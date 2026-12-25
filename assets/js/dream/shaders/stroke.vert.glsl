#version 300 es
precision highp float;

const vec2 SCENE = vec2(2560.0, 1904.0);
const vec2 PIVOT = vec2(1500.0, 950.0);
const float FOCUS = 0.62;
const float GRAIN_LIFT = 1.055;
const vec4 NOWHERE = vec4(2.0, 2.0, 2.0, 1.0);

in vec2 place;
in vec4 form;
in vec4 ink;
in vec3 traits;

uniform vec2 viewport, camera;
uniform vec3 frame, spot;
uniform vec4 memory, whirls[10];
uniform float dolly, arrived, drift, wind, frayed;

flat out vec4 pigment, shape;
flat out float pixel, seed;
out vec2 local, paper;

vec2 whirl(vec2 p) {
  if (wind == 0.0) return p;
  for (int i = 0; i < whirls.length(); i++) {
    vec2 away = p - whirls[i].xy;
    float near = exp(-dot(away, away) / (whirls[i].z * whirls[i].z));
    float turn = whirls[i].w * wind * near;
    p = whirls[i].xy + mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * away * (1.0 - 0.22 * near * wind);
  }
  return p;
}

vec2 project(vec2 p, float nearness) {
  return frame.xy + (p + ((p - PIVOT) * dolly - camera) * nearness) * frame.z;
}

float ragged(vec2 middle, vec2 along, float h, float r, float luck) {
  vec2 span = abs(along) * h * 0.7 + r * 1.4;
  float sides = min((middle.x - span.x) / 120.0, (SCENE.x - middle.x - span.x) / 90.0);
  return smoothstep(0.0, 0.7, min(sides, (middle.y - span.y) / frayed) + luck * 0.6 - 0.35);
}

void main() {
  gl_Position = NOWHERE;
  float nearness = traits.x * 1.1 - FOCUS;
  float luck = traits.z;
  float born = smoothstep(0.0, 0.24, arrived * 1.24 - traits.y);
  if (born < 0.004) return;

  vec2 rest = place * spot.z + spot.xy;
  vec2 center = whirl(rest);
  vec2 away = (project(center, nearness) - memory.xy) / memory.zw;
  float gone = smoothstep(0.7, 1.1, length(away) + (luck - 0.5) * 0.45 + (1.0 - form.w) * 0.12 + wind * 0.28);
  float life = born * (1.0 - gone);
  if (life < 0.004) return;

  float loose = drift > 0.0 ? 1.0 - born : 0.0;
  float a = form.x + loose * (luck - 0.5) * 2.2;
  float h = 2.0 * pow(210.0, form.y) * (1.0 - 0.7 * loose) * spot.z;
  float b = form.z * 0.6 * h;
  float r = 0.9 * pow(80.0 / 0.9, form.w) * spot.z;
  vec2 along = vec2(cos(a), sin(a));
  vec2 across = vec2(-along.y, along.x);
  if (wind > 0.0) {
    vec2 tail = whirl(rest - along * h - across * b), head = whirl(rest + along * h - across * b);
    vec2 chord = head - tail;
    float longest = mix(420.0, 45.0, smoothstep(0.4, 0.68, wind)) * spot.z;
    h = clamp(length(chord) * 0.5, r, max(min(h * (2.6 - 1.5 * form.w), longest), r));
    along = chord / max(length(chord), 0.001);
    across = vec2(-along.y, along.x);
    b = clamp(-dot((head + tail) * 0.5 - center, across), -0.7 * h, 0.7 * h);
  }

  pixel = 1.0 / frame.z;
  vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1);
  local.x = mix(-h, h, corner.x);
  local.y = mix(-r - max(b, 0.0) - pixel, r - min(b, 0.0) + pixel, corner.y);

  vec2 eddy = vec2(sin(place.y / 210.0 + luck * 5.0), cos(place.x / 260.0 + fract(luck * 57.0) * 5.0));
  vec2 stray = eddy * loose * loose + vec2(-away.y, away.x) * gone * gone * 0.6;
  vec2 spread = project(center + along * local.x + across * local.y + stray * drift * spot.z, nearness);
  vec2 clip = spread / viewport * 2.0 - 1.0;
  paper = (spread - frame.xy) / frame.z;
  seed = luck;
  gl_Position = vec4(clip.x, -clip.y, 0.0, 1.0);

  float opacity = life * min(0.62 + 0.38 * r / (24.0 * spot.z), 1.0);
  if (frayed > 0.0) opacity *= ragged(place, along, h, r, luck);
  shape = vec4(h, b, r, opacity);
  pigment = vec4(ink.rgb * GRAIN_LIFT, ink.a);
}
