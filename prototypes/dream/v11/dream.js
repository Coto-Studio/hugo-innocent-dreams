(function () {
  const canvas = document.getElementById('drawing');
  const stage = document.getElementById('stage');
  const dream = document.getElementById('dream');
  const words = document.getElementById('words');
  const cue = document.getElementById('cue');
  const site = document.getElementById('site');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

  const UNIT = 1.6;
  const SCENE = {
    top: 40,
    bottom: 1176,
    lift: 0.42,
    wide: { aspect: 1.35, span: 1560, center: 790, rise: 60, ghost: { size: 1, x: -1112, y: 42 }, beast: { size: 1, x: -34, y: 0 } },
    narrow: { aspect: 0.5, span: 940, center: 970, rise: 460, ghost: { size: 0.8, x: -418, y: 25 }, beast: { size: 0.9, x: -2, y: 118 } },
  };
  const STILL = { size: 1, x: 0, y: 0 };
  const KINDS = { paint: 0, chalk: 1, shade: 2 };

  const BEATS = {
    title: { leave: [0.03, 0.42] },
    room: { arrive: [0.25, 0.98] },
    man: { arrive: [1.06, 1.72] },
    beast: { arrive: [0.82, 1.76] },
    ghost: { arrive: [1.0, 1.72], leave: [2.5, 2.78] },
    swirl: [2.1, 3.06],
    close: [2.16, 3.14],
    whole: 2.08,
  };
  const ENTRANCE = { title: [0.2, 3.0], subtitle: [1.1, 3.9], cue: [3.6, 4.5] };
  const PLAY = { picture: 9.2, pause: 0.8, page: 6.5 };
  const RISE = 1.7;

  const WHIRLS = [
    { x: 440, y: 313, reach: 360, turn: -6.5 },
    { x: 680, y: 780, reach: 260, turn: 5.5 },
    { x: 330, y: 1340, reach: 360, turn: -5.5 },
    { x: 2500, y: 580, reach: 330, turn: 6 },
    { x: 1368, y: 148, reach: 300, turn: 5 },
    { x: 2040, y: 390, reach: 330, turn: -5.5 },
    { x: 2020, y: 1200, reach: 400, turn: 5 },
    { x: 1250, y: 1450, reach: 480, turn: -4.5 },
    { x: 1180, y: 660, reach: 320, turn: -5 },
    { x: 1600, y: 850, reach: 1100, turn: 1.5 },
  ];

  const FORMS = {
    room: { order: [0.5, 0.3, 0.2], from: [1440, 420], reach: [1900, 1700], inward: false, drift: 170, swept: true },
    man: { order: [0.74, 0.12, 0.14], from: [1660, 780], reach: [1100, 1100], inward: true, drift: 80, swept: false },
    beast: { order: [1.9, 0.06, 0.1], from: [1900, 1700], reach: [700, 9000], inward: false, drift: 110, swept: true },
    ghost: { order: [0.05, 0.12, 0.4], from: [2100, 1640], reach: [9000, 1150], inward: false, drift: 300, swept: false },
  };

  const FACE = { x: 1590, y: 850, width: 400, height: 580, at: 0.74, last: 0.3, wide: 3.5 };
  const GHOST = { x: 2080, y: 1100, width: 280, height: 640 };
  const FOCUS_DEPTH = 0.62;
  const REACH = { x: 46, y: 24 };
  const DOLLY = { from: 0.2, to: -0.12 };
  const GRAIN = 0.05;
  const SMOKE_ROOM = 220;
  const SETTLE = { scroll: 0.11, pointer: 0.22 };

  const VERTEX = `#version 300 es
    precision highp float;
    in vec2 position;
    in float angle, halfLength, bend, radius, tone, depth, fleck;
    uniform vec2 viewport, origin, camera, scene, sweepFrom, sweepReach;
    uniform float scale, focus, rise, dolly, arrive, drift, wind, leave;
    uniform vec4 memory;
    uniform vec3 ramp[9];
    uniform vec3 place, order;
    uniform highp int kind;
    uniform bool frayed, inward, steady;
    uniform vec4 whirls[${WHIRLS.length}];
    flat out vec3 color;
    flat out vec4 shape;
    flat out float pixel;
    out vec2 local;
    out vec2 paper;

    float chance(vec2 p) {
      return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
    }

    vec2 whirl(vec2 p) {
      if (wind <= 0.0) return p;
      for (int i = 0; i < whirls.length(); i++) {
        vec2 away = p - whirls[i].xy;
        float near = exp(-dot(away, away) / (whirls[i].z * whirls[i].z));
        float turn = whirls[i].w * wind * near;
        p = whirls[i].xy + mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * away * (1.0 - 0.22 * near * wind);
      }
      return p;
    }

    vec2 project(vec2 p, float nearness) {
      vec2 seen = p - camera * nearness + (p - vec2(1500.0, 950.0)) * nearness * dolly;
      return origin + seen * scale;
    }

    void main() {
      vec2 middle = position * 65535.0 / 16.0;
      float luck = chance(middle), other = chance(middle.yx + 5.0);

      float where = clamp(length((middle - sweepFrom) / sweepReach), 0.0, 1.0);
      if (inward) where = 1.0 - where;
      float spread = inward ? 1.0 - 0.85 * radius : 1.0;
      float turn = dot(order, vec3(1.0 - radius, where * spread, luck * spread));
      float born = smoothstep(0.0, 0.24, arrive * 1.24 - turn);
      if (born < 0.004) {
        gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
        return;
      }

      float level = depth * 255.0;
      bool dyed = frayed && level > 200.5;
      float nearness = (dyed ? (level - 201.0) / 100.0 : level / 200.0) - focus;
      vec2 center = whirl(middle * place.x + place.yz);
      vec2 away = (project(center, nearness) - memory.xy) / memory.zw;
      float gone = steady ? leave : smoothstep(0.7, 1.1, length(away) + (luck - 0.5) * 0.45 + (1.0 - radius) * 0.12 + wind * 0.28);
      float life = born * (1.0 - gone);
      if (life < 0.004) {
        gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
        return;
      }

      float unborn = 1.0 - born;
      vec2 swirl = vec2(sin(middle.y / 210.0 + luck * 5.0), cos(middle.x / 260.0 + other * 5.0));
      vec2 stray = swirl * unborn * unborn;
      if (!steady) stray += vec2(-away.y, away.x) * gone * gone * 0.6;

      float moving = step(0.001, drift);
      float a = angle * 255.0 / 256.0 * 3.14159265 + moving * unborn * (luck - 0.5) * 2.2;
      float h = 2.0 * pow(210.0, halfLength) * mix(1.0, 0.3 + 0.7 * born, moving) * place.x;
      float b = (bend * 255.0 - 128.0) / 127.0 * 0.6 * h;
      float r = 0.9 * pow(80.0 / 0.9, radius) * place.x;
      vec2 along = vec2(cos(a), sin(a));
      vec2 across = vec2(-along.y, along.x);
      if (wind > 0.0) {
        vec2 rest = middle * place.x + place.yz;
        vec2 tail = whirl(rest - along * h - across * b), head = whirl(rest + along * h - across * b);
        vec2 chord = head - tail;
        h = clamp(length(chord) * 0.5, r, h * (2.6 - 1.5 * radius));
        along = chord / max(length(chord), 0.001);
        across = vec2(-along.y, along.x);
        b = clamp(-dot((head + tail) * 0.5 - center, across), -0.7 * h, 0.7 * h);
      }
      pixel = 1.0 / scale;

      vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1);
      local.x = mix(-h, h, corner.x);
      local.y = mix(-r - max(b, 0.0) - pixel, r - min(b, 0.0) + pixel, corner.y);
      paper = center + along * local.x + across * local.y;

      vec2 clip = project(paper + stray * drift * place.x, nearness) / viewport * 2.0 - 1.0;
      gl_Position = vec4(clip.x, -clip.y, 0.0, 1.0);

      float opacity = (r > 24.0 * place.x ? 1.0 : 0.62 + 0.38 * r / (24.0 * place.x)) * life;
      if (frayed) {
        vec2 span = abs(along) * h * 0.7 + r * 1.4;
        float reach = min(min((middle.x - span.x) / 120.0, (scene.x - middle.x - span.x) / 90.0), (middle.y - span.y) / rise);
        opacity *= smoothstep(0.0, 0.7, reach + luck * 0.6 - 0.35);
      }
      shape = vec4(h, b, r, opacity);
      float stop = tone * 8.0;
      int low = int(min(floor(stop), 7.0));
      float hue = fleck * 255.0;
      vec2 tint = vec2(floor(hue / 16.0), mod(hue, 16.0)) / 7.5 - 1.0;
      vec3 shift = tint.x * vec3(1.0, 0.0, -2.623) + tint.y * vec3(1.0, -0.509, 0.0);
      int dye = int(tone * 255.0 + 0.5) * 256 + int(fleck * 255.0 + 0.5);
      color = dyed ? vec3(dye >> 11, (dye >> 5) & 63, dye & 31) / vec3(31.0, 63.0, 31.0) : kind != 0
        ? tone * (1.0 + shift * 0.09)
        : mix(ramp[low], ramp[low + 1], stop - float(low)) + shift * 0.07;
    }`;

  const NOISE = `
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
    ${NOISE}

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

  const SHEET = `#version 300 es
    void main() {
      gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0, 0.0, 1.0);
    }`;

  const SMOKE = `#version 300 es
    precision highp float;
    uniform sampler2D lettering;
    uniform vec2 viewport, mist;
    uniform float density, clock;
    out vec4 result;
    ${NOISE}

    void main() {
      vec2 p = vec2(gl_FragCoord.x, viewport.y - gl_FragCoord.y) / density;
      vec2 curl = vec2(cloud(p * 0.0042 + vec2(3.1, clock * 0.1)), cloud(p * 0.0042 + vec2(17.7, -clock * 0.08))) - 0.5;
      vec2 wisp = vec2(cloud(p * 0.015 + curl * 2.0 + 9.0), cloud(p * 0.015 - curl * 2.0 + vec2(31.0, clock * 0.2))) - 0.5;
      float patchy = smoothstep(0.25, 0.75, cloud(p * 0.0045 + vec2(clock * 0.03, 5.0)));

      float light = 0.0;
      for (int line = 0; line < 2; line++) {
        float k = clamp(mist[line] * 1.4 - patchy * 0.4, 0.0, 1.0);
        if (k >= 1.0) continue;
        if (mist[line] <= 0.0) {
          light += texture(lettering, p * density / viewport)[line];
          continue;
        }
        vec2 pull = (curl * 330.0 + wisp * 130.0 + vec2(0.0, 110.0)) * k * k;
        float soft = 16.0 * k + 26.0 * k * k;
        float ink = 0.0, seed = hash(gl_FragCoord.xy + clock);
        for (int i = 0; i < 24; i++) {
          float t = (float(i) + seed) / 24.0;
          float spin = (float(i) + seed) * 2.39996;
          vec2 at = p + pull * (0.35 + 0.65 * t) + vec2(cos(spin), sin(spin)) * soft * sqrt(t);
          ink += texture(lettering, at * density / viewport)[line];
        }
        light += ink / 24.0 * pow(1.0 - k, 1.6) * (1.0 + 3.0 * k);
      }
      result = vec4(min(light, 1.0));
    }`;

  const VEIL = `#version 300 es
    precision highp float;
    uniform vec4 memory, ghost;
    uniform vec2 viewport;
    uniform float density, clock, closing, company;
    out vec4 result;
    ${NOISE}

    void main() {
      vec2 p = vec2(gl_FragCoord.x, viewport.y - gl_FragCoord.y);
      vec2 away = (p - memory.xy) / memory.zw;
      float far = length(away);
      float turn = 2.2 * exp(-far) + clock;
      vec2 q = mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * (p - memory.xy) / density;
      vec2 curl = vec2(cloud(q * 0.006 + 3.1), cloud(q * 0.006 + 17.7)) - 0.5;
      float smoke = cloud(q * 0.008 + curl * 2.6 + 9.0) - 0.5;
      float edge = far + smoke * 1.1 * smoothstep(0.1, 0.5, closing);
      float light = (1.0 - smoothstep(0.55, 1.15, edge)) * (1.0 - smoothstep(0.84, 1.0, closing));
      float beside = length((p - ghost.xy) / ghost.zw) + smoke * 0.7;
      light = max(light, company * (1.0 - smoothstep(0.75, 1.3, beside)));
      result = vec4(0.0, 0.0, 0.0, 1.0 - light);
    }`;

  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' });
  const camera = { x: 0, y: 0, toX: 0, toY: 0 };
  const scroll = { at: 0, to: 0 };
  let layers = [];
  let strokes;
  let smoke;
  let veil;
  let blank;
  let lettering;
  let written = false;
  let opened = 0;
  let loaded = 0;
  let last = 0;
  let frame = 0;
  let playing = 0;

  const clamp = (v) => Math.min(Math.max(v, 0), 1);
  const ease = (v) => v * v * (3 - 2 * v);
  const along = ([from, to], v) => clamp((v - from) / (to - from));

  function link(vertex, fragment, names) {
    const program = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, text);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
    return { program, at: Object.fromEntries(names.map((name) => [name, gl.getUniformLocation(program, name)])) };
  }

  function prepareSmoke() {
    smoke = link(SHEET, SMOKE, ['lettering', 'viewport', 'mist', 'density', 'clock']);
    veil = link(SHEET, VEIL, ['memory', 'ghost', 'viewport', 'density', 'clock', 'closing', 'company']);
    blank = gl.createVertexArray();
    lettering = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, lettering);
    for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE);
    for (const size of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, size, gl.LINEAR);
  }

  function prepareStrokes(source) {
    strokes = link(VERTEX, FRAGMENT, [
      'viewport', 'origin', 'camera', 'scene', 'sweepFrom', 'sweepReach', 'scale', 'focus', 'rise', 'dolly', 'arrive',
      'drift', 'ramp', 'place', 'order', 'kind', 'frayed', 'inward', 'steady', 'leave', 'whirls', 'wind', 'memory', 'grain',
    ]);
    gl.useProgram(strokes.program);
    gl.uniform3fv(strokes.at.ramp, source.ramp.flat());
    gl.uniform1f(strokes.at.focus, FOCUS_DEPTH);
    gl.uniform2f(strokes.at.scene, source.width, source.height);
    gl.uniform1f(strokes.at.grain, GRAIN);

    const bytes = Uint8Array.from(atob(source.data), (c) => c.charCodeAt(0));
    const byteBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, byteBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW);

    const total = source.layers.reduce((sum, layer) => sum + layer.count, 0);
    const x = new Uint16Array(bytes.buffer, 0, total);
    const y = new Uint16Array(bytes.buffer, total * 2, total);
    const pairs = new Uint16Array(total * 2);
    for (let i = 0; i < total; i++) {
      pairs[i * 2] = x[i];
      pairs[i * 2 + 1] = y[i];
    }
    const pairBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, pairBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, pairs, gl.STATIC_DRAW);

    let first = 0;
    layers = source.layers.map(({ name: layerName, count, kind }) => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      const point = (name, buffer, parts, type, offset) => {
        const slot = gl.getAttribLocation(strokes.program, name);
        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
        gl.enableVertexAttribArray(slot);
        gl.vertexAttribPointer(slot, parts, type, true, 0, offset);
        gl.vertexAttribDivisor(slot, 1);
      };
      point('position', pairBuffer, 2, gl.UNSIGNED_SHORT, first * 4);
      ['angle', 'halfLength', 'bend', 'radius', 'tone', 'depth', 'fleck'].forEach((name, i) =>
        point(name, byteBuffer, 1, gl.UNSIGNED_BYTE, total * (4 + i) + first),
      );
      first += count;
      return { vao, count, kind, name: layerName };
    });
  }

  function writeWords() {
    const density = canvas.width / stage.clientWidth;
    const sheet = document.createElement('canvas');
    sheet.width = canvas.width;
    sheet.height = canvas.height;
    const pen = sheet.getContext('2d');
    pen.scale(density, density);
    const home = stage.getBoundingClientRect();
    const range = document.createRange();
    const walker = document.createTreeWalker(words, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      const style = getComputedStyle(node.parentElement);
      pen.fillStyle = words.firstElementChild.contains(node) ? '#f00' : '#0f0';
      pen.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
      const { fontBoundingBoxAscent: up, fontBoundingBoxDescent: down } = pen.measureText('x');
      for (let i = 0; i < node.length; i++) {
        if (!node.data[i].trim()) continue;
        range.setStart(node, i);
        range.setEnd(node, i + 1);
        const box = range.getBoundingClientRect();
        const letter = style.textTransform === 'uppercase' ? node.data[i].toUpperCase() : node.data[i];
        pen.fillText(letter, box.left - home.left, box.top - home.top + (box.height - up - down) / 2 + up);
      }
    }
    gl.bindTexture(gl.TEXTURE_2D, lettering);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, sheet);
    written = true;
  }

  function placement() {
    const { clientWidth: w, clientHeight: h } = stage;
    const { wide, narrow, top, bottom, lift } = SCENE;
    const t = clamp((w / h - narrow.aspect) / (wide.aspect - narrow.aspect));
    const between = (a, b) => a + (b - a) * t;
    const spot = (name) => ({
      size: between(narrow[name].size, wide[name].size),
      x: between(narrow[name].x, wide[name].x),
      y: between(narrow[name].y, wide[name].y),
    });
    const zoom = Math.min(h / (bottom - top), w / between(narrow.span, wide.span));
    const floor = h - (h - (bottom - top) * zoom) * lift;
    return {
      floor,
      scale: zoom / UNIT,
      left: w / 2 - between(narrow.center, wide.center) * zoom,
      top: floor - bottom * zoom,
      rise: between(narrow.rise, wide.rise),
      spots: { ghost: spot('ghost'), beast: spot('beast') },
    };
  }

  function remembered(place, density, closing) {
    const { clientWidth: w } = stage;
    const { width, height } = window.DREAM_STROKES;
    const x = place.left + FACE.x * place.scale;
    const y = place.top + FACE.y * place.scale;
    const reachX = Math.max(x - Math.max(place.left, 0), Math.min(place.left + width * place.scale, w) - x);
    const reachY = Math.max(y - Math.max(place.top, 0), Math.min(place.top + height * place.scale, place.floor) - y);
    const narrowing = clamp(closing / FACE.at);
    const fading = clamp((closing - FACE.at) / (1 - FACE.at));
    const radius = (reach, face) => (reach * FACE.wide) ** (1 - narrowing) * (face * place.scale) ** narrowing * FACE.last ** fading;
    return [x, y, radius(reachX, FACE.width), radius(reachY, FACE.height)].map((v) => v * density);
  }

  function haunted(place, density) {
    const { size, x, y } = place.spots.ghost;
    const across = place.left + (GHOST.x * size + x * UNIT) * place.scale;
    const down = place.top + (GHOST.y * size + y * UNIT) * place.scale;
    return [across, down, GHOST.width * size * place.scale, GHOST.height * size * place.scale].map((v) => v * density);
  }

  function drawVeil(place, memory, density, closing) {
    gl.useProgram(veil.program);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform4f(veil.at.memory, ...memory);
    gl.uniform4f(veil.at.ghost, ...haunted(place, density));
    gl.uniform1f(veil.at.company, 1 - along(BEATS.ghost.leave, scroll.at) ** 4);
    gl.uniform2f(veil.at.viewport, canvas.width, canvas.height);
    gl.uniform1f(veil.at.density, density);
    gl.uniform1f(veil.at.closing, closing);
    gl.uniform1f(veil.at.clock, reducedMotion.matches ? 0 : closing * 1.6);
    gl.bindVertexArray(blank);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  function drawStrokes(place, density, memory) {
    const at = strokes.at;
    const calm = reducedMotion.matches;
    gl.useProgram(strokes.program);
    gl.uniform2f(at.viewport, canvas.width, canvas.height);
    gl.uniform2f(at.origin, place.left * density, place.top * density);
    gl.uniform1f(at.scale, place.scale * density);
    gl.uniform2f(at.camera, camera.x * REACH.x, camera.y * REACH.y);
    gl.uniform1f(at.rise, place.rise);
    gl.uniform4fv(at.whirls, WHIRLS.flatMap(({ x, y, reach, turn }) => [x, y, reach, turn]));
    gl.uniform1f(at.dolly, calm ? 0 : DOLLY.from + (DOLLY.to - DOLLY.from) * clamp(scroll.at / BEATS.close[1]));
    gl.uniform4f(at.memory, ...memory);
    for (const layer of layers) {
      const beat = BEATS[layer.name];
      const form = FORMS[layer.name];
      const arrive = along(beat.arrive, scroll.at) * loaded;
      if (arrive <= 0) continue;
      const spot = place.spots[layer.name] ?? STILL;
      if (layer.kind === 'chalk') gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_COLOR);
      else if (layer.kind === 'shade') gl.blendFunc(gl.ZERO, gl.ONE_MINUS_SRC_COLOR);
      else gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.uniform1i(at.kind, KINDS[layer.kind]);
      gl.uniform1i(at.frayed, layer.name === 'room');
      gl.uniform1i(at.inward, form.inward);
      gl.uniform1i(at.steady, Boolean(beat.leave));
      gl.uniform1f(at.leave, beat.leave ? ease(along(beat.leave, scroll.at)) : 0);
      gl.uniform1f(at.wind, calm || !form.swept ? 0 : along(BEATS.swirl, scroll.at) ** 1.3);
      gl.uniform1f(at.arrive, arrive);
      gl.uniform1f(at.drift, calm ? 0 : form.drift);
      gl.uniform3f(at.order, ...form.order);
      gl.uniform2f(at.sweepFrom, ...form.from);
      gl.uniform2f(at.sweepReach, ...form.reach);
      gl.uniform3f(at.place, spot.size, spot.x * UNIT, spot.y * UNIT);
      gl.bindVertexArray(layer.vao);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, layer.count);
    }
  }

  function drawSmoke(mist, density) {
    gl.useProgram(smoke.program);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.bindTexture(gl.TEXTURE_2D, lettering);
    gl.uniform2f(smoke.at.viewport, canvas.width, canvas.height);
    gl.uniform2f(smoke.at.mist, ...mist);
    gl.uniform1f(smoke.at.density, density);
    gl.uniform1f(smoke.at.clock, Math.min(opened, 20) + scroll.at * 6);
    const home = stage.getBoundingClientRect();
    const box = words.getBoundingClientRect();
    gl.enable(gl.SCISSOR_TEST);
    gl.scissor(
      Math.floor((box.left - home.left - SMOKE_ROOM) * density),
      Math.floor((home.bottom - box.bottom - SMOKE_ROOM) * density),
      Math.ceil((box.width + SMOKE_ROOM * 2) * density),
      Math.ceil((box.height + SMOKE_ROOM * 2) * density),
    );
    gl.bindVertexArray(blank);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.disable(gl.SCISSOR_TEST);
  }

  function draw() {
    const calm = reducedMotion.matches;
    const leaving = along(BEATS.title.leave, scroll.at);
    const mist = ['title', 'subtitle'].map((name) => Math.max(1 - ease(along(ENTRANCE[name], opened)), leaving));
    const misty = Math.max(...mist) > 0;
    const smoking = gl && written && misty && !calm;
    words.style.opacity = smoking || leaving >= 1 ? 0 : calm || !gl ? 1 - mist[0] : written || !misty ? 1 : 0;
    cue.style.setProperty('--cue', along(ENTRANCE.cue, opened) * (1 - clamp(leaving * 3)));
    cue.style.visibility = leaving > 0.4 ? 'hidden' : 'visible';

    if (!gl) {
      const seen = along([BEATS.room.arrive[0], BEATS.man.arrive[1]], scroll.at) * (1 - along(BEATS.close, scroll.at));
      stage.style.setProperty('--seen', seen);
      return;
    }

    const place = placement();
    const density = canvas.width / stage.clientWidth;
    stage.style.setProperty('--floor', `${place.floor}px`);
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0, 0, 0, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    const closing = along(BEATS.close, scroll.at);
    if (layers.length && closing < 1) {
      const memory = remembered(place, density, closing);
      drawStrokes(place, density, memory);
      if (closing > 0) drawVeil(place, memory, density, closing);
    }
    if (smoking && leaving < 1) drawSmoke(mist, density);
  }

  function step(now) {
    const seconds = Math.min((now - last) / 1000, 0.1);
    last = now;
    opened += seconds;
    if (layers.length) loaded = clamp(loaded + seconds / 1.2);
    const calm = reducedMotion.matches;
    scroll.at += (scroll.to - scroll.at) * (calm ? 1 : 1 - Math.exp(-seconds / SETTLE.scroll));
    if (Math.abs(scroll.to - scroll.at) < 0.0005) scroll.at = scroll.to;
    const follow = 1 - Math.exp(-seconds / SETTLE.pointer);
    camera.x += (camera.toX - camera.x) * follow;
    camera.y += (camera.toY - camera.y) * follow;
    draw();

    const busy =
      opened < ENTRANCE.cue[1] ||
      (layers.length && loaded < 1) ||
      scroll.at !== scroll.to ||
      Math.abs(camera.toX - camera.x) + Math.abs(camera.toY - camera.y) > 0.002;
    frame = busy ? requestAnimationFrame(step) : 0;
  }

  function wake() {
    if (frame) return;
    last = performance.now();
    frame = requestAnimationFrame(step);
  }

  function follow() {
    const risen = clamp(1 - site.getBoundingClientRect().top / stage.clientHeight);
    site.style.setProperty('--late', reducedMotion.matches ? 0 : risen - risen ** RISE);
    scroll.to = Math.min(-dream.getBoundingClientRect().top / stage.clientHeight, BEATS.close[1] + 0.1);
    wake();
  }

  function look(x, y) {
    const still = reducedMotion.matches;
    camera.toX = still ? 0 : x;
    camera.toY = still ? 0 : y;
    wake();
  }

  function resize() {
    if (gl) {
      const density = Math.min(Math.max(devicePixelRatio, 1.5), 2.5);
      canvas.width = Math.round(stage.clientWidth * density);
      canvas.height = Math.round(stage.clientHeight * density);
      if (document.fonts.status === 'loaded') writeWords();
    }
    follow();
  }

  function stop() {
    cancelAnimationFrame(playing);
    playing = 0;
  }

  function play(event) {
    if (reducedMotion.matches) return;
    event.preventDefault();
    stop();
    const from = scrollY;
    const picture = dream.offsetTop + BEATS.whole * stage.clientHeight;
    const page = site.getBoundingClientRect().top + scrollY;
    const began = performance.now();
    const roll = (now) => {
      const seconds = (now - began) / 1000;
      const first = clamp(seconds / PLAY.picture);
      const second = 1 - (1 - clamp((seconds - PLAY.picture - PLAY.pause) / PLAY.page) ** 2.2) ** 1.2;
      scrollTo(0, from + (picture - from) * (0.7 * first + 0.3 * ease(first)) + (page - picture) * second);
      playing = second < 1 ? requestAnimationFrame(roll) : 0;
      if (!playing) site.focus({ preventScroll: true });
    };
    playing = requestAnimationFrame(roll);
  }

  function begin() {
    if (!gl) return;
    prepareStrokes(window.DREAM_STROKES);
    wake();
  }

  if (gl) {
    prepareSmoke();
    addEventListener('pointermove', (event) => {
      if (event.pointerType === 'touch') return;
      look((event.clientX / innerWidth) * 2 - 1, (event.clientY / innerHeight) * 2 - 1);
    });
    document.documentElement.addEventListener('pointerleave', () => look(0, 0));
  } else {
    document.body.classList.add('no-webgl');
  }

  addEventListener('scroll', follow, { passive: true });
  for (const type of ['wheel', 'touchstart', 'keydown', 'pointerdown']) addEventListener(type, stop, { passive: true });
  cue.addEventListener('click', play);
  new ResizeObserver(resize).observe(stage);
  document.fonts.ready.then(resize);
  if (window.DREAM_STROKES) begin();
  else document.querySelector('script[src="strokes.js"]').addEventListener('load', begin);
})();
