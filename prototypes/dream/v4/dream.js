(function () {
  const source = window.DREAM_STROKES;
  const canvas = document.getElementById('drawing');
  const review = document.getElementById('review');
  const stage = document.getElementById('stage');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

  const UNIT = 1.6;
  const SCENE = {
    top: 40,
    bottom: 1176,
    wide: { aspect: 1.35, span: 1560, center: 790, rise: 60, ghost: { size: 1, x: -1112, y: 42 }, beast: { size: 1, x: -34, y: 0 } },
    narrow: { aspect: 0.5, span: 1000, center: 965, rise: 460, ghost: { size: 0.8, x: -440, y: 25 }, beast: { size: 1, x: -140, y: 0 } },
  };
  const STILL = { size: 1, x: 0, y: 0 };
  const DREAM = {
    wall: ['#3d0018', '#b3002d', '#ff4433', '#ff8f40', '#ffd873'],
    lit: ['#4d0a0a', '#cf3412', '#ff9500', '#ffc21a', '#ffe985'],
    drape: ['#2e0016', '#8c0030', '#dc1236', '#ff4b38', '#ffab58'],
    mirror: ['#2e0012', '#9c0029', '#f5203a', '#ffa010', '#ffe06a'],
    light: ['#8a2600', '#f08700', '#ffc928', '#ffe978', '#fffbd8'],
    frame: ['#420a08', '#b84a10', '#f7a400', '#ffce36', '#fff0a4'],
    wood: ['#24001a', '#7a0035', '#cc1c45', '#ff6b48', '#ffc06c'],
    floor: ['#420a10', '#b8330f', '#ff7f0e', '#ffb31c', '#ffe276'],
    chair: ['#200014', '#740030', '#c41d3f', '#ff6a43', '#ffc06c'],
    cushion: ['#420a10', '#b32a12', '#ff8420', '#ffbf40', '#ffea9c'],
    skin: ['#2c0f10', '#873f28', '#d98d5a', '#ffc690', '#ffedcd'],
    hair: ['#17070f', '#552630', '#a8664e', '#e6b386', '#fce3bd'],
    shirt: ['#1d0f30', '#53346e', '#bd8290', '#fbd2a4', '#fff2d6'],
  };
  const KINDS = { paint: 0, chalk: 1, shade: 2 };
  const COMES_WITH = { beast: 'man' };
  const COLORED = ['room'];
  const FOCUS_DEPTH = 0.62;
  const REACH = { x: 46, y: 24 };
  const EASE = 0.07;
  const GRAIN = 0.05;

  const VERTEX = `#version 300 es
    precision highp float;
    in vec2 position;
    in float angle, halfLength, bend, radius, tone, depth, fleck, material;
    uniform vec2 viewport, origin, camera;
    uniform float scale, focus;
    uniform vec3 ramp[9];
    uniform vec3 dye[117];
    uniform float dream, rise, warmth;
    uniform highp int kind;
    uniform vec3 place;
    uniform vec2 scene;
    uniform bool frayed;
    flat out vec3 color;
    flat out vec4 shape;
    flat out float pixel;
    out vec2 local;
    out vec2 paper;

    const vec3 LUMA = vec3(0.299, 0.587, 0.114);
    const vec3 CRIMSON = vec3(0.93, 0.04, 0.2);
    const vec3 GOLD = vec3(1.0, 0.66, 0.06);
    const vec3 WARM_GRAY = vec3(1.07, 0.98, 0.91);

    float chance(vec2 p) {
      return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
    }

    void main() {
      vec2 middle = position * 65535.0 / 16.0;
      float a = angle * 255.0 / 256.0 * 3.14159265;
      float h = 2.0 * pow(210.0, halfLength);
      float b = (bend * 255.0 - 128.0) / 127.0 * 0.6 * h;
      float r = 0.9 * pow(80.0 / 0.9, radius);
      vec2 along = vec2(cos(a), sin(a));
      vec2 across = vec2(-along.y, along.x);
      pixel = 1.0 / (scale * place.x);

      vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1);
      local.x = mix(-h, h, corner.x);
      local.y = mix(-r - max(b, 0.0) - pixel, r - min(b, 0.0) + pixel, corner.y);
      paper = middle + along * local.x + across * local.y;

      vec2 set = paper * place.x + place.yz;
      float nearness = depth * 255.0 / 200.0;
      vec2 seen = set - camera * (nearness - focus);
      vec2 clip = (origin + seen * scale) / viewport * 2.0 - 1.0;
      gl_Position = vec4(clip.x, -clip.y, 0.0, 1.0);

      float opacity = r > 24.0 ? 1.0 : 0.62 + 0.38 * r / 24.0;
      if (frayed) {
        vec2 span = abs(along) * h * 0.7 + r * 1.4;
        float reach = min(min((middle.x - span.x) / 120.0, (scene.x - middle.x - span.x) / 90.0), (middle.y - span.y) / rise);
        opacity *= smoothstep(0.0, 0.7, reach + chance(middle) * 0.6 - 0.35);
      }
      shape = vec4(h, b, r, opacity);
      float stop = tone * 8.0;
      int low = int(min(floor(stop), 7.0));
      float hue = fleck * 255.0;
      vec2 tint = vec2(floor(hue / 16.0), mod(hue, 16.0)) / 7.5 - 1.0;
      vec3 shift = tint.x * vec3(1.0, 0.0, -2.623) + tint.y * vec3(1.0, -0.509, 0.0);
      if (kind != 0) {
        color = tone * (1.0 + shift * 0.09);
        if (kind == 2) color *= mix(vec3(1.0), vec3(0.9, 1.0, 0.95), dream);
        return;
      }
      vec3 memory = mix(ramp[low], ramp[low + 1], stop - float(low));
      memory = mix(memory, dot(memory, LUMA) * WARM_GRAY, warmth);
      int first = int(material * 255.0 + 0.5) * 9 + low;
      vec3 vivid = mix(dye[first], dye[first + 1], stop - float(low));
      float luck = chance(middle.yx + 7.0);
      if (first < 9) {
        float dusk = 1.0 - smoothstep(150.0, 1000.0, middle.x);
        float glow = exp(-dot(middle - vec2(1440.0, 420.0), middle - vec2(1440.0, 420.0)) / 260000.0);
        int other = low + (dusk > glow ? 18 : 9);
        vivid = mix(vivid, mix(dye[other], dye[other + 1], stop - float(low)), max(dusk, glow) * (0.35 + 0.65 * luck));
      }
      vec3 light = mix(CRIMSON, GOLD, clamp((middle.x - 900.0) / 1000.0 + (luck - 0.5) * 0.9, 0.0, 1.0));
      vivid = mix(vivid, light * dot(vivid, LUMA) / dot(light, LUMA), 0.32 * chance(middle + 3.0));
      float far = min(length((middle - vec2(1500.0, 950.0)) / vec2(1500.0, 1100.0)), 1.0);
      float order = far * 0.65 + chance(middle.yx) * 0.35;
      color = mix(memory, vivid, smoothstep(0.0, 0.25, dream * 1.25 - order)) + shift * 0.07;
    }`;

  const FRAGMENT = `#version 300 es
    precision highp float;
    flat in vec3 color;
    flat in vec4 shape;
    flat in float pixel;
    in vec2 local;
    in vec2 paper;
    uniform highp int kind;
    uniform float grain;
    out vec4 result;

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

    void main() {
      float u = local.x / shape.x, u2 = u * u;
      float slope = 2.0 * shape.y * u / shape.x;
      float distance = abs(local.y + shape.y * u2) / sqrt(1.0 + slope * slope);
      float width = shape.z * (1.0 - u2) * (1.0 + 0.6 * u2);
      float feather = max(0.7 * shape.z, pixel);
      float edge = clamp((width - distance + 0.5 * (feather - 0.7 * shape.z)) / feather, 0.0, 1.0);
      float alpha = shape.w * edge * edge * (3.0 - 2.0 * edge);
      if (alpha < 0.003) discard;
      float bite = (tooth(paper * 0.55) * 0.6 + tooth(paper * 0.21 + 40.0) * 0.4 - 0.5) * grain;
      result = kind != 0
        ? vec4(color * alpha * (kind == 1 ? 1.25 + bite * 3.0 : 1.0 + bite), 1.0)
        : vec4(color + bite * smoothstep(0.02, 0.3, color.g), alpha);
    }`;

  const gl = source && canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' });
  const camera = { x: 0, y: 0, toX: 0, toY: 0 };
  let uniforms;
  let frame = 0;

  function compile(type, text) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, text);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
    return shader;
  }

  function toLab(hex) {
    const [r, g, b] = [1, 3, 5].map((i) => {
      const v = parseInt(hex.slice(i, i + 2), 16) / 255;
      return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [
      0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
      1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
      0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
    ];
  }

  function toColor([L, a, b]) {
    const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
    const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
    const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
    return [
      4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
      -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
      -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
    ].map((v) => {
      const c = Math.min(Math.max(v, 0), 1);
      return c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055;
    });
  }

  function blend(colors) {
    const labs = colors.map(toLab);
    return Array.from({ length: 9 }, (_, i) => {
      const low = Math.min(Math.floor(i / 2), 3);
      return toColor(labs[low].map((v, c) => v + (labs[low + 1][c] - v) * (i / 2 - low)));
    }).flat();
  }

  function prepare() {
    const program = gl.createProgram();
    gl.attachShader(program, compile(gl.VERTEX_SHADER, VERTEX));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, FRAGMENT));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);

    const names = ['viewport', 'origin', 'camera', 'scale', 'focus', 'ramp', 'kind', 'place', 'scene', 'frayed', 'grain', 'dye', 'dream', 'rise', 'warmth'];
    uniforms = Object.fromEntries(names.map((name) => [name, gl.getUniformLocation(program, name)]));
    gl.uniform3fv(uniforms.ramp, source.ramp.flat());
    gl.uniform1f(uniforms.focus, FOCUS_DEPTH);
    gl.uniform2f(uniforms.scene, source.width, source.height);
    gl.uniform1f(uniforms.grain, GRAIN);
    gl.uniform3fv(uniforms.dye, source.materials.flatMap((name) => blend(DREAM[name])));

    const bytes = Uint8Array.from(atob(source.data), (c) => c.charCodeAt(0));
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW);

    const total = source.layers.reduce((sum, layer) => sum + layer.count, 0);
    const columns = ['angle', 'halfLength', 'bend', 'radius', 'tone', 'depth', 'fleck', 'material'];
    const pairs = new Uint8Array(total * 4);
    const x = new Uint16Array(bytes.buffer, 0, total);
    const y = new Uint16Array(bytes.buffer, total * 2, total);
    const xy = new Uint16Array(pairs.buffer);
    for (let i = 0; i < total; i++) {
      xy[i * 2] = x[i];
      xy[i * 2 + 1] = y[i];
    }
    const byteBuffer = gl.getParameter(gl.ARRAY_BUFFER_BINDING);
    const pairBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, pairBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, pairs, gl.STATIC_DRAW);

    let first = 0;
    return source.layers.map(({ name: layerName, count, kind }) => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      const point = (name, buffer, parts, type, offset) => {
        const slot = gl.getAttribLocation(program, name);
        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
        gl.enableVertexAttribArray(slot);
        gl.vertexAttribPointer(slot, parts, type, true, 0, offset);
        gl.vertexAttribDivisor(slot, 1);
      };
      point('position', pairBuffer, 2, gl.UNSIGNED_SHORT, first * 4);
      columns.forEach((name, i) => point(name, byteBuffer, 1, gl.UNSIGNED_BYTE, total * (4 + i) + first));
      first += count;
      return { vao, count, kind, name: layerName };
    });
  }

  function placement() {
    const { clientWidth: w, clientHeight: h } = stage;
    const { wide, narrow, top, bottom } = SCENE;
    const t = Math.min(Math.max((w / h - narrow.aspect) / (wide.aspect - narrow.aspect), 0), 1);
    const between = (a, b) => a + (b - a) * t;
    const spot = (name) => ({
      size: between(narrow[name].size, wide[name].size),
      x: between(narrow[name].x, wide[name].x),
      y: between(narrow[name].y, wide[name].y),
    });
    const zoom = Math.min(h / (bottom - top), w / between(narrow.span, wide.span));
    return {
      scale: zoom / UNIT,
      left: w / 2 - between(narrow.center, wide.center) * zoom,
      top: h - bottom * zoom,
      rise: between(narrow.rise, wide.rise),
      spots: { ghost: spot('ghost'), beast: spot('beast') },
    };
  }

  function draw() {
    const density = Math.min(Math.max(devicePixelRatio, 1.5), 2.5);
    const w = Math.round(stage.clientWidth * density);
    const h = Math.round(stage.clientHeight * density);
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    const place = placement();
    const dream = 1 - review.elements.fade.value / 100;
    if (!gl) return;

    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform2f(uniforms.viewport, w, h);
    gl.uniform2f(uniforms.origin, place.left * density, place.top * density);
    gl.uniform1f(uniforms.scale, place.scale * density);
    gl.uniform2f(uniforms.camera, camera.x * REACH.x, camera.y * REACH.y);
    gl.uniform1f(uniforms.rise, place.rise);
    gl.enable(gl.BLEND);
    for (const layer of layers) {
      if (!review.elements[COMES_WITH[layer.name] ?? layer.name].checked) continue;
      const spot = place.spots[layer.name] ?? STILL;
      if (layer.kind === 'chalk') gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_COLOR);
      else if (layer.kind === 'shade') gl.blendFunc(gl.ZERO, gl.ONE_MINUS_SRC_COLOR);
      else gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.uniform1i(uniforms.kind, KINDS[layer.kind]);
      const colored = COLORED.includes(layer.name);
      gl.uniform1f(uniforms.dream, colored ? dream : 0);
      gl.uniform1f(uniforms.warmth, colored ? 0 : dream);
      gl.uniform1i(uniforms.frayed, layer.name === 'room');
      gl.uniform3f(uniforms.place, spot.size, spot.x * UNIT, spot.y * UNIT);
      gl.bindVertexArray(layer.vao);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, layer.count);
    }
  }

  function step() {
    camera.x += (camera.toX - camera.x) * EASE;
    camera.y += (camera.toY - camera.y) * EASE;
    draw();
    const moving = Math.abs(camera.toX - camera.x) + Math.abs(camera.toY - camera.y) > 0.002;
    frame = moving ? requestAnimationFrame(step) : 0;
  }

  function wake() {
    if (!frame) frame = requestAnimationFrame(step);
  }

  function look(x, y) {
    const still = reducedMotion.matches;
    camera.toX = still ? 0 : x;
    camera.toY = still ? 0 : y;
    wake();
  }

  let layers = [];
  if (gl) {
    layers = prepare();
    addEventListener('pointermove', (event) => {
      if (event.pointerType === 'touch') return;
      look((event.clientX / innerWidth) * 2 - 1, (event.clientY / innerHeight) * 2 - 1);
    });
    document.documentElement.addEventListener('pointerleave', () => look(0, 0));
  } else {
    document.body.classList.add('no-webgl');
  }

  review.addEventListener('input', () => {
    document.body.classList.toggle('plain', !review.elements.title.checked);
    wake();
  });
  function resize() {
    const text = document.querySelector('#intro p').getBoundingClientRect();
    stage.style.setProperty('--text-end', `${text.bottom - stage.getBoundingClientRect().top}px`);
    wake();
  }

  new ResizeObserver(resize).observe(stage);
  document.fonts.ready.then(resize);
  draw();
})();
