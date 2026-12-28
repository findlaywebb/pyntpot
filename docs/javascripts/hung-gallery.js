// The hung gallery's one script. Without it the pages are whole: every picture, detail, word, table and index is in them.
// It adds the close view, the stages, the readings, the box that narrows the index, and the mark on the room in front of you,
// and it asks again for a picture that does not come.
// The pages are written by tests/support/hung_*.py. No library, no build step, and nothing asked of another site.
'use strict';
const $ = (selector, within = document) => within.querySelector(selector);
const $$ = (selector, within = document) => [...within.querySelectorAll(selector)];
const make = (tag, properties = {}, ...children) => {
  const made = Object.assign(document.createElement(tag), properties);
  made.append(...children);
  return made;
};
const clamp = (value, least, most) => Math.min(Math.max(value, least), most);

// A picture that does not come. GitHub is slow to find a file that nobody has asked it for in ten minutes, and a browser asks
// once. So a picture that failed, or of which nothing is there eight seconds after it came near, is asked for again, up to five
// times, each after a longer wait and no two at one moment.
const WAITS = [500, 2000, 5000, 12000, 30000], tried = new WeakMap(), asking = new WeakSet();
const came = picture => picture.complete && picture.naturalWidth > 0;
async function askAgain(picture) {
  const times = tried.get(picture) ?? 0;
  if (asking.has(picture) || times === WAITS.length) return;
  asking.add(picture);
  tried.set(picture, times + 1);
  await new Promise(go => setTimeout(go, WAITS[times] * (1 + Math.random() / 2)));
  // The browser keeps what this brings, and the picture is then set from it. The first asking may have been answered meanwhile.
  const bring = async () => {
    const answer = await fetch(picture.src, { cache: 'reload', signal: AbortSignal.timeout(20000) });
    return answer.ok && (await answer.blob()).size > 0;
  };
  const got = came(picture) || await bring().catch(() => false);
  asking.delete(picture);
  if (!got) askAgain(picture);
  else if (!came(picture)) picture.src = picture.src;
}
const askIfLate = picture => setTimeout(() => { if (!picture.complete && !picture.naturalWidth) askAgain(picture); }, 8000);
function watchPictures() {
  const failed = () => $$('img').filter(picture => picture.src && picture.complete && !picture.naturalWidth);
  document.addEventListener('error', event => { if (event.target.src) askAgain(event.target); }, true);
  failed().forEach(askAgain);
  // Back from the page before, or back on the network, with some still missing.
  const afresh = () => failed().forEach(picture => { tried.delete(picture); askAgain(picture); });
  for (const back of ['pageshow', 'online']) addEventListener(back, afresh);
  // A browser asks for a picture further down the page when it is about a screen away.
  const near = new IntersectionObserver(seen => {
    for (const { isIntersecting, target } of seen) if (isIntersecting) { near.unobserve(target); askIfLate(target); }
  }, { rootMargin: '100%' });
  $$('img').forEach(picture => near.observe(picture));
}

// The bar. On the first page it marks the room in front of you, and on a phone it keeps the marked name in sight.
function markRooms() {
  const bar = $('header nav'), links = $$('[data-room]', bar), rooms = links.map(link => document.getElementById(link.dataset.room));
  const show = link => {
    const all = bar.getBoundingClientRect(), one = link.getBoundingClientRect();
    if (one.left < all.left || one.right > all.right) bar.scrollLeft += one.left - all.left - 40;
  };
  let marked = $('[aria-current]', bar);
  if (!links.length) { if (marked) show(marked); return; }
  marked = null;
  const mark = () => {
    const link = links[rooms.findLastIndex(room => room.getBoundingClientRect().top < innerHeight / 2)] ?? null;
    if (link === marked) return;
    marked?.removeAttribute('aria-current');
    marked = link;
    if (marked) { marked.setAttribute('aria-current', 'true'); show(marked); }
  };
  addEventListener('scroll', mark, { passive: true });
  mark();
}

// The index: type to narrow it. What was typed stays in the address, so going back finds it again.
function narrowIndex(into) {
  const entries = $$('[data-find]'), groups = $$('.group'), jumps = $$('.jump li');
  const box = make('input', { type: 'search', id: 'find', autocomplete: 'off' }), found = make('output', { htmlFor: 'find' });
  into.append(make('label', { htmlFor: 'find', textContent: 'Find' }), box, found);
  const narrow = () => {
    const words = box.value.toLowerCase().split(/\s+/).filter(Boolean), shown = new Set();
    for (const entry of entries) {
      entry.hidden = !words.every(word => entry.dataset.find.includes(word));
      if (!entry.hidden) shown.add($('a', entry).href);
    }
    groups.forEach((group, number) => { jumps[number].hidden = group.hidden = !$('[data-find]:not([hidden])', group); });
    found.textContent = !words.length ? '' : shown.size === 1 ? '1 picture' : shown.size ? `${shown.size} pictures` : 'None';
    const typed = box.value.trim();
    history.replaceState(null, '', location.pathname + (typed ? '?find=' + encodeURIComponent(typed) : '') + location.hash);
  };
  box.value = new URLSearchParams(location.search).get('find') ?? '';
  if (box.value) narrow();
  box.addEventListener('input', narrow);
}

// The close view: the sheet in a window that scrolls, tile by tile, from the whole of it to four times full size. At full
// size a pixel of the sheet is a pixel of the window. The spot at the middle is in the address, and how near it is, in hundredths
// of full size: nothing for full size itself, and 0 for the whole sheet, whatever size that is in another window.
const NEAREST = 4;
function closeView({ size: [wide, high], tile, small }) {
  const plate = $('#plate'), picture = $('img', plate);
  const whole = make('div'), near = make('div', { className: 'near', tabIndex: 0 }, whole);
  near.setAttribute('role', 'region');
  near.setAttribute('aria-label', picture.alt + '. Drag or use the arrow keys to move, scroll or use + and - to zoom, 0 for the whole sheet.');
  const key = make('img', { src: small, alt: '' }), here = make('i'), corner = make('div', { className: 'key' }, key, here);
  corner.setAttribute('aria-hidden', 'true');
  const button = (textContent, says) => { const made = make('button', { type: 'button', textContent }); if (says) made.setAttribute('aria-label', says); return made; };
  const out = button('\u2212', 'Zoom out'), into = button('+', 'Zoom in'), shut = button('Close'), over = make('div', { className: 'over' }, out, into, shut);
  const box = make('dialog', {}, near, corner, over);
  box.setAttribute('aria-label', $('h1').textContent + ', close view');
  whole.style.backgroundImage = `url("${picture.src}")`;
  document.body.append(box);
  const closer = make('button', { type: 'button', textContent: 'Look closer' });
  $('.act').append(closer);

  const laid = new Set();
  let opener = closer, pushed = false, timer = 0, scale = 1, fitted = false;
  // The least there is: the whole sheet with a little of the wall round it, or full size in a window larger than the sheet.
  const least = () => Math.min(1, 0.96 * Math.min(near.offsetWidth / wide, near.offsetHeight / high));
  const centre = () => [near.clientWidth / 2, near.clientHeight / 2];
  const spotUnder = ([x, y]) => [(near.scrollLeft + x - whole.offsetLeft) / (wide * scale), (near.scrollTop + y - whole.offsetTop) / (high * scale)].map(share => clamp(share, 0, 1));
  const markOf = spot => '#at-' + spot.map(share => Math.round(share * 100)).join('-') + (scale === 1 ? '' : fitted ? '-0' : '-' + Math.round(scale * 100));
  const spotOf = () => { const found = /^#at-(\d+)-(\d+)(?:-(\d+))?$/.exec(location.hash); return found && [[found[1] / 100, found[2] / 100], (found[3] ?? 100) / 100]; };
  const mark = () => {
    clearTimeout(timer);
    timer = setTimeout(() => { if (box.open) history.replaceState(null, '', markOf(spotUnder(centre()))); }, 250);
  };
  const draw = () => {
    const left = (near.scrollLeft - whole.offsetLeft) / scale, top = (near.scrollTop - whole.offsetTop) / scale;
    const across = near.clientWidth / scale, down = near.clientHeight / scale;
    // Far off, the picture behind the tiles is already as fine as the screen, and they are neither fetched nor shown.
    const far = scale * devicePixelRatio <= picture.getAttribute('width') / wide;
    whole.classList.toggle('far', far);
    if (!far) lay(left, top, left + across, top + down);
    corner.hidden = across >= wide && down >= high;
    near.classList.toggle('still', corner.hidden);
    out.setAttribute('aria-disabled', scale <= least());
    into.setAttribute('aria-disabled', scale >= NEAREST);
    const wider = key.offsetWidth / wide, higher = key.offsetHeight / high;
    Object.assign(here.style, {
      left: key.offsetLeft + clamp(left, 0, wide) * wider + 'px', top: key.offsetTop + clamp(top, 0, high) * higher + 'px',
      width: Math.min(across, wide) * wider + 'px', height: Math.min(down, high) * higher + 'px',
    });
  };
  const lay = (left, top, right, bottom) => {
    for (let row = Math.max(0, Math.floor(top / tile)); row * tile < Math.min(bottom, high); row++) {
      for (let column = Math.max(0, Math.floor(left / tile)); column * tile < Math.min(right, wide); column++) {
        const name = `${column}-${row}`;
        if (laid.has(name)) continue;
        laid.add(name);
        const piece = make('img', { alt: '', draggable: false, src: `tiles/${name}.webp` }), share = (pixels, of) => pixels / of * 100 + '%';
        Object.assign(piece.style, {
          left: share(column * tile, wide), top: share(row * tile, high),
          width: share(Math.min(tile, wide - column * tile), wide), height: share(Math.min(tile, high - row * tile), high),
          visibility: 'hidden',
        });
        // Until a tile is there, or where it cannot be had, the picture behind it shows, larger and softer.
        piece.addEventListener('load', () => { piece.style.visibility = ''; });
        whole.append(piece);
        askIfLate(piece);
      }
    }
  };
  // Every change of size: `spot` of the sheet goes under the point `at` of the window, and is what was there unless it is given.
  const zoom = (to, at = centre(), spot = spotUnder(at)) => {
    scale = clamp(to, least(), NEAREST);
    fitted = scale === least();
    Object.assign(whole.style, { width: wide * scale + 'px', height: high * scale + 'px' });
    near.scrollLeft = whole.offsetLeft + spot[0] * wide * scale - at[0];
    near.scrollTop = whole.offsetTop + spot[1] * high * scale - at[1];
    draw();
    mark();
  };
  // A step stops at full size on its way past it, where the sheet is at its sharpest.
  const step = (by, at) => { const to = scale * by; zoom((scale - 1) * (to - 1) < 0 ? 1 : to, at); };
  const open = (spot, from, to = 1) => {
    if (!box.open) { box.showModal(); near.focus({ preventScroll: true }); }
    zoom(to, centre(), spot);
    if (from) { opener = from; history.pushState(null, '', markOf(spot)); pushed = true; }
  };
  const close = () => {
    if (pushed) { pushed = false; history.back(); } else { history.replaceState(null, '', location.pathname); box.close(); }
  };
  const follow = () => {
    const found = spotOf();
    if (found) open(found[0], null, found[1]); else if (box.open) { pushed = false; box.close(); }
  };
  addEventListener('popstate', follow);
  plate.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    const at = picture.getBoundingClientRect();
    // `detail` is nought when the click came from a key, and then there is no spot under a pointer.
    open(event.detail ? [(event.clientX - at.left) / at.width, (event.clientY - at.top) / at.height] : [0.5, 0.5], plate);
  });
  closer.addEventListener('click', () => open([0.5, 0.5], closer));
  shut.addEventListener('click', close);
  box.addEventListener('cancel', event => { event.preventDefault(); close(); });
  box.addEventListener('close', () => { clearTimeout(timer); opener.focus({ preventScroll: true }); });
  near.addEventListener('scroll', () => { draw(); mark(); }, { passive: true });
  addEventListener('resize', () => { if (box.open) zoom(fitted ? 0 : scale); });
  key.addEventListener('load', () => { if (box.open) draw(); });

  // A press on a button by pointer leaves the focus on the sheet, so that the arrow keys go on moving it.
  over.addEventListener('mousedown', event => event.preventDefault());
  out.addEventListener('click', () => step(1 / 1.5));
  into.addEventListener('click', () => step(1.5));
  near.addEventListener('dblclick', event => step(2, [event.clientX, event.clientY]));
  box.addEventListener('keydown', event => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    const act = { '+': () => step(1.5), '=': () => step(1.5), '-': () => step(1 / 1.5), 0: () => zoom(0) }[event.key];
    if (act) { event.preventDefault(); act(); }
  });
  // The wheel. Two fingers on a trackpad come as a wheel with the Control key, in small amounts, or in Safari as a gesture.
  box.addEventListener('wheel', event => {
    if (!event.deltaY) return;
    event.preventDefault();
    const turned = event.deltaY * (event.deltaMode ? 33 : 1) * (event.ctrlKey ? 0.01 : 0.0015);
    zoom(scale * Math.exp(-clamp(turned, -0.3, 0.3)), [event.clientX, event.clientY]);
  }, { passive: false });
  let pinch = null, gripped = 1;
  box.addEventListener('gesturestart', event => { event.preventDefault(); gripped = scale; });
  box.addEventListener('gesturechange', event => { event.preventDefault(); if (!pinch) zoom(gripped * event.scale, [event.clientX, event.clientY]); });
  // Two fingers on a phone. One finger is the browser's own scrolling.
  const fingers = ({ touches: [one, two] }) => ({ apart: Math.hypot(one.clientX - two.clientX, one.clientY - two.clientY), at: [(one.clientX + two.clientX) / 2, (one.clientY + two.clientY) / 2] });
  const touched = event => {
    if (event.touches.length !== 2) { pinch = null; return; }
    const { apart, at } = fingers(event);
    pinch = { apart, scale, spot: spotUnder(at) };
  };
  for (const change of ['touchstart', 'touchend', 'touchcancel']) near.addEventListener(change, touched, { passive: true });
  near.addEventListener('touchmove', event => {
    if (!pinch) return;
    if (event.cancelable) event.preventDefault();
    const { apart, at } = fingers(event);
    zoom(pinch.scale * apart / pinch.apart, at, pinch.spot);
  }, { passive: false });

  let held = null;
  near.addEventListener('pointerdown', event => {
    if (event.pointerType !== 'mouse' || event.button !== 0) return;
    held = [event.clientX + near.scrollLeft, event.clientY + near.scrollTop];
    near.setPointerCapture(event.pointerId);
  });
  near.addEventListener('pointermove', event => {
    if (held) { near.scrollLeft = held[0] - event.clientX; near.scrollTop = held[1] - event.clientY; }
  });
  for (const over of ['pointerup', 'pointercancel']) near.addEventListener(over, () => { held = null; });
  const jump = event => { const at = key.getBoundingClientRect(); zoom(scale, centre(), [(event.clientX - at.left) / at.width, (event.clientY - at.top) / at.height]); };
  corner.addEventListener('pointerdown', event => { event.preventDefault(); corner.setPointerCapture(event.pointerId); jump(event); });
  corner.addEventListener('pointermove', event => { if (corner.hasPointerCapture(event.pointerId)) jump(event); });
  follow();
}

// A slider under the picture, which says in words where it stands.
function slider(name, count, move) {
  const range = make('input', { type: 'range', min: 0, max: count - 1, step: 1, value: count - 1, id: 'at-' + name.toLowerCase() });
  const says = make('output', { htmlFor: range.id });
  range.addEventListener('input', () => move(Number(range.value)));
  $('.tools').append(make('div', { className: 'tool' }, make('label', { htmlFor: range.id, textContent: name }), range, says));
  return { range, say: (words, ...more) => { says.replaceChildren(words, ...more); range.setAttribute('aria-valuetext', words); } };
}

// The stages: the sheet as it stood after each painting call of its own script. The last of them is nearly the
// finished picture and not always quite, so the slider's last place is the finished picture itself.
function showStages(stages) {
  const last = stages.length - 1, held = new Map();
  let asked = last, shown = null;
  const load = number => {
    if (!held.has(number)) {
      const stage = make('img', { alt: '', className: 'stage', decoding: 'sync', src: `stages/${String(number).padStart(2, '0')}.webp` });
      stage.addEventListener('load', () => { if (asked === number) show(); });
      stage.addEventListener('error', () => askAgain(stage));
      askIfLate(stage);
      held.set(number, stage);
    }
    return held.get(number);
  };
  const { range, say } = slider('Stages', stages.length, number => { asked = number; show(); });
  function show() {
    const stage = asked === last ? null : load(asked), words = `${asked + 1} of ${last + 1}: ${stage ? stages[asked].says : 'finished'}`;
    if (stage && !came(stage)) { say(words + ', still loading'); return; }
    shown?.remove();
    shown = stage;
    if (!stage) { say(words); return; }
    $('.sheet a').after(stage);
    say(words, ' ', make('code', { textContent: stages[asked].by }));
  }
  show();
  // They come after the page's own pictures, so that each is there when the slider passes it. A visitor who saves data has them
  // when the slider is taken hold of.
  const all = () => stages.slice(0, last).forEach((_, number) => load(number));
  if (!navigator.connection?.saveData) addEventListener('load', all, { once: true });
  for (const near of ['pointerenter', 'focus']) range.addEventListener(near, all, { once: true });
}

// The readings: the number behind the mark that is pointed at, or that the slider has come to.
function showReadings({ name, near, marks }) {
  const sheet = $('.sheet'), spot = make('i', { className: 'spot', hidden: true });
  sheet.append(spot);
  const read = number => {
    const { box: [left, top, right, bottom], says } = marks[number];
    Object.assign(spot.style, { left: left * 100 + '%', top: top * 100 + '%', width: (right - left) * 100 + '%', height: (bottom - top) * 100 + '%' });
    spot.hidden = false;
    range.value = number;
    say(says);
  };
  const { range, say } = slider(name, marks.length, read);
  say(marks[marks.length - 1].says);
  // Bars side by side are read from anywhere over or under them, between the highest top and the lowest foot.
  const highest = Math.min(...marks.map(mark => mark.box[1])), lowest = Math.max(...marks.map(mark => mark.box[3]));
  const nearest = (x, y) => {
    let best = -1, least = 0.75;
    marks.forEach(({ box: [left, top, right, bottom] }, number) => {
      const far = Math.max(Math.abs(x - (left + right) / 2) / (right - left), Math.abs(y - (top + bottom) / 2) / (bottom - top));
      if (far < least) { least = far; best = number; }
    });
    return best;
  };
  const under = (x, y) => (y < highest || y > lowest ? -1 : marks.findIndex(({ box }) => x >= box[0] && x < box[2]));
  sheet.addEventListener('pointermove', event => {
    if (event.pointerType !== 'mouse') return;
    const at = sheet.getBoundingClientRect(), number = (near ? nearest : under)((event.clientX - at.left) / at.width, (event.clientY - at.top) / at.height);
    if (number >= 0) read(number);
  });
}

watchPictures();
markRooms();
if ($('.find')) narrowIndex($('.find'));
if ($('#data')) {
  const data = JSON.parse($('#data').textContent);
  if (data.reading) showReadings(data.reading);
  if (data.stages) showStages(data.stages);
  if (data.size) closeView(data);
}
