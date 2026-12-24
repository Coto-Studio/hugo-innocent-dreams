import sheet from './shaders/sheet.vert.glsl';
import smokeFragment from './shaders/smoke.frag.glsl';
import veilFragment from './shaders/veil.frag.glsl';
import { link } from './webgl.js';

const SMOKE_MARGIN = 220;

function drawLetters(words, stage, width, height) {
  const density = width / stage.clientWidth;
  const page = Object.assign(document.createElement('canvas'), { width, height });
  const pen = page.getContext('2d');
  pen.scale(density, density);
  const home = stage.getBoundingClientRect();
  const range = document.createRange();
  for (const [index, line] of [...words.children].entries()) {
    const { fontStyle, fontWeight, fontSize, fontFamily, textTransform } = getComputedStyle(line);
    pen.fillStyle = ['#f00', '#0f0'][index];
    pen.font = `${fontStyle} ${fontWeight} ${fontSize} ${fontFamily}`;
    const { fontBoundingBoxAscent: up, fontBoundingBoxDescent: down } = pen.measureText('x');
    const walker = document.createTreeWalker(line, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      for (let i = 0; i < node.length; i++) {
        range.setStart(node, i);
        range.setEnd(node, i + 1);
        const letter = textTransform === 'uppercase' ? node.data[i].toUpperCase() : node.data[i];
        const box = range.getBoundingClientRect();
        if (!letter.trim() || !box.width) continue;
        pen.fillText(letter, box.left - home.left, box.top - home.top + (box.height - up - down) / 2 + up);
      }
    }
  }
  return page;
}

export function createSmoke(gl, words, stage) {
  const { program, at } = link(gl, sheet, smokeFragment);
  const lettering = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, lettering);
  for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);

  function write() {
    gl.texImage2D(
      gl.TEXTURE_2D,
      0,
      gl.RGBA,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      drawLetters(words, stage, gl.drawingBufferWidth, gl.drawingBufferHeight),
    );
  }

  function draw({ mist, clock, density }) {
    const home = stage.getBoundingClientRect();
    const box = words.getBoundingClientRect();
    const corner = [box.left - home.left - SMOKE_MARGIN, home.bottom - box.bottom - SMOKE_MARGIN];
    const size = [box.width + SMOKE_MARGIN * 2, box.height + SMOKE_MARGIN * 2];
    gl.useProgram(program);
    gl.uniform2f(at.viewport, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.uniform2fv(at.mist, mist);
    gl.uniform1f(at.density, density);
    gl.uniform1f(at.clock, clock);
    gl.bindVertexArray(null);
    gl.enable(gl.SCISSOR_TEST);
    gl.scissor(...[...corner, ...size].map((v) => Math.floor(v * density)));
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.disable(gl.SCISSOR_TEST);
  }

  return { write, draw };
}

export function createVeil(gl) {
  const { program, at } = link(gl, sheet, veilFragment);
  return function drawVeil({ frame, memory, closing, density, calm }) {
    gl.useProgram(program);
    gl.uniform4fv(at.memory, memory);
    gl.uniform3fv(at.frame, frame);
    gl.uniform2f(at.viewport, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.uniform1f(at.density, density);
    gl.uniform1f(at.closing, closing);
    gl.uniform1f(at.clock, calm ? 0 : closing * 1.6);
    gl.bindVertexArray(null);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  };
}
