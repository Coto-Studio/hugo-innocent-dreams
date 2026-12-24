(function () {
  const source = window.DREAM_STROKES;
  const canvas = document.getElementById('drawing');
  const original = document.getElementById('original');
  const review = document.getElementById('review');
  const wipe = document.getElementById('wipe');
  const stage = document.getElementById('stage');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

  const PHONE = 736;
  const FOCUS_DEPTH = 0.62;
  const REACH = { x: 46, y: 24 };
  const EASE = 0.07;
  const GRAIN = 0.05;

  const VERTEX = `#version 300 es
    precision highp float;
    in vec2 position;
    in float angle, halfLength, bend, radius, tone, depth, fleck;
    uniform vec2 viewport, origin, camera;
    uniform float scale, focus;
    uniform vec3 ramp[9];
    uniform bool isChalk;
    flat out vec3 color;
    flat out vec4 shape;
    flat out float pixel;
    out vec2 local;
    out vec2 paper;

    void main() {
      vec2 middle = position * 65535.0 / 16.0;
      float a = angle * 255.0 / 256.0 * 3.14159265;
      float h = 2.0 * pow(210.0, halfLength);
      float b = (bend * 255.0 - 128.0) / 127.0 * 0.6 * h;
      float r = 0.9 * pow(80.0 / 0.9, radius);
      vec2 along = vec2(cos(a), sin(a));
      vec2 across = vec2(-along.y, along.x);
      pixel = 1.0 / scale;

      vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1);
      local.x = mix(-h, h, corner.x);
      local.y = mix(-r - max(b, 0.0) - pixel, r - min(b, 0.0) + pixel, corner.y);
      paper = middle + along * local.x + across * local.y;

      float nearness = depth * 255.0 / 200.0;
      vec2 seen = paper - camera * (nearness - focus);
      vec2 clip = (origin + seen * scale) / viewport * 2.0 - 1.0;
      gl_Position = vec4(clip.x, -clip.y, 0.0, 1.0);

      float opacity = r > 24.0 ? 1.0 : 0.62 + 0.38 * r / 24.0;
      shape = vec4(h, b, r, opacity);
      float stop = tone * 8.0;
      int low = int(min(floor(stop), 7.0));
      float hue = fleck * 255.0;
      vec2 tint = vec2(floor(hue / 16.0), mod(hue, 16.0)) / 7.5 - 1.0;
      vec3 shift = tint.x * vec3(1.0, 0.0, -2.623) + tint.y * vec3(1.0, -0.509, 0.0);
      color = isChalk
        ? tone * (1.0 + shift * 0.14)
        : mix(ramp[low], ramp[low + 1], stop - float(low)) + shift * 0.07;
    }`;

  const FRAGMENT = `#version 300 es
    precision highp float;
    flat in vec3 color;
    flat in vec4 shape;
    flat in float pixel;
    in vec2 local;
    in vec2 paper;
    uniform bool isChalk;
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
      result = isChalk
        ? vec4(color * alpha * (1.0 + bite * 3.0), 1.0)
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

  function prepare() {
    const program = gl.createProgram();
    gl.attachShader(program, compile(gl.VERTEX_SHADER, VERTEX));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, FRAGMENT));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);

    const names = ['viewport', 'origin', 'camera', 'scale', 'focus', 'ramp', 'isChalk', 'grain'];
    uniforms = Object.fromEntries(names.map((name) => [name, gl.getUniformLocation(program, name)]));
    gl.uniform3fv(uniforms.ramp, source.ramp.flat());
    gl.uniform1f(uniforms.focus, FOCUS_DEPTH);
    gl.uniform1f(uniforms.grain, GRAIN);

    const bytes = Uint8Array.from(atob(source.data), (c) => c.charCodeAt(0));
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW);

    const total = source.layers.reduce((a, b) => a + b);
    const columns = ['angle', 'halfLength', 'bend', 'radius', 'tone', 'depth', 'fleck'];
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
    return source.layers.map((count, index) => {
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
      return { vao, count, isChalk: index === 1 };
    });
  }

  function placement() {
    const { clientWidth: w, clientHeight: h } = stage;
    const ratio = source.width / source.height;
    if (document.body.dataset.view === 'full') {
      const width = Math.min(w, h * ratio);
      return { width, left: (w - width) / 2, top: (h - width / ratio) / 2 };
    }
    const phone = innerWidth <= PHONE;
    const width = Math.max(innerHeight * (phone ? 1.35 : 1.9), w * 1.2);
    return { width, left: w - width + (phone ? 130 : 108), top: 0 };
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
    original.style.backgroundSize = `${place.width}px auto`;
    original.style.backgroundPosition = `${place.left}px ${place.top}px`;
    if (!gl) return;

    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform2f(uniforms.viewport, w, h);
    gl.uniform2f(uniforms.origin, place.left * density, place.top * density);
    gl.uniform1f(uniforms.scale, (place.width * density) / source.width);
    gl.uniform2f(uniforms.camera, camera.x * REACH.x, camera.y * REACH.y);
    gl.enable(gl.BLEND);
    for (const layer of layers) {
      if (layer.isChalk) gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_COLOR);
      else gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.uniform1i(uniforms.isChalk, layer.isChalk);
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
    const still = reducedMotion.matches || Number(wipe.value) > 0;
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
    canvas.hidden = true;
    document.documentElement.style.setProperty('--wipe', '100%');
  }

  review.addEventListener('input', () => {
    document.body.dataset.view = review.elements.view.value;
    if (gl) document.documentElement.style.setProperty('--wipe', `${wipe.value}%`);
    look(0, 0);
  });
  new ResizeObserver(wake).observe(stage);
  draw();
})();
