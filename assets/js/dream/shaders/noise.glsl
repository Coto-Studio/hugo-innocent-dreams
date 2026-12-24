float hash(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}

float tooth(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + 1.0), f.x), f.y);
}

float cloud(vec2 p) {
  float sum = 0.0, weight = 0.5;
  for (int i = 0; i < 3; i++) {
    sum += tooth(p) * weight;
    p = mat2(1.6, 1.2, -1.2, 1.6) * p + 7.3;
    weight *= 0.45;
  }
  return sum / 0.826;
}
