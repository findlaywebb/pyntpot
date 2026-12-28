// The hung gallery's one script. Without it the pages are whole: every picture, detail, word, table and index is in them.
// It adds the close view, the stages, the readings, the box that narrows the index, and the mark on the room in front of you.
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

// The close view: the sheet at full size in a window that scrolls, tile by tile. The spot at its middle is in the address.
function closeView({ size: [wide, high], tile, small }) {
  const plate = $('#plate'), picture = $('img', plate);
  const whole = make('div'), near = make('div', { className: 'near', tabIndex: 0 }, whole);
  near.setAttribute('role', 'region');
  near.setAttribute('aria-label', picture.alt + '. At full size: scroll, drag or use the arrow keys.');
  const key = make('img', { src: small, alt: '' }), here = make('i'), corner = make('div', { className: 'key' }, key, here);
  corner.setAttribute('aria-hidden', 'true');
  const shut = make('button', { type: 'button', textContent: 'Close' });
  const box = make('dialog', {}, near, corner, make('div', { className: 'over' }, shut));
  box.setAttribute('aria-label', $('h1').textContent + ', close view');
  Object.assign(whole.style, { width: wide + 'px', height: high + 'px', backgroundImage: `url("${picture.src}")` });
  document.body.append(box);
  const closer = make('button', { type: 'button', textContent: 'Look closer' });
  $('.act').append(closer);

  const laid = new Set();
  let opener = closer, pushed = false, timer = 0;
  const middle = () => [(near.scrollLeft + near.clientWidth / 2) / whole.offsetWidth, (near.scrollTop + near.clientHeight / 2) / whole.offsetHeight].map(share => clamp(share, 0, 1));
  const markOf = spot => '#at-' + spot.map(share => Math.round(share * 100)).join('-');
  const spotOf = () => { const found = /^#at-(\d+)-(\d+)$/.exec(location.hash); return found && [found[1] / 100, found[2] / 100]; };
  const draw = () => {
    const left = near.scrollLeft - whole.offsetLeft, top = near.scrollTop - whole.offsetTop;
    for (let row = Math.max(0, Math.floor(top / tile)); row * tile < Math.min(top + near.clientHeight, high); row++) {
      for (let column = Math.max(0, Math.floor(left / tile)); column * tile < Math.min(left + near.clientWidth, wide); column++) {
        const name = `${column}-${row}`;
        if (laid.has(name)) continue;
        laid.add(name);
        const piece = make('img', { alt: '', draggable: false, src: `tiles/${name}.webp` });
        Object.assign(piece.style, { left: column * tile + 'px', top: row * tile + 'px', width: Math.min(tile, wide - column * tile) + 'px', height: Math.min(tile, high - row * tile) + 'px' });
        // Where a tile cannot be had the picture behind it shows, larger and softer.
        piece.addEventListener('error', () => piece.remove());
        whole.append(piece);
      }
    }
    const across = key.offsetWidth / wide, down = key.offsetHeight / high;
    Object.assign(here.style, {
      left: key.offsetLeft + clamp(left, 0, wide) * across + 'px', top: key.offsetTop + clamp(top, 0, high) * down + 'px',
      width: Math.min(near.clientWidth, wide) * across + 'px', height: Math.min(near.clientHeight, high) * down + 'px',
    });
  };
  const go = ([across, down]) => {
    near.scrollLeft = across * whole.offsetWidth - near.clientWidth / 2;
    near.scrollTop = down * whole.offsetHeight - near.clientHeight / 2;
    draw();
  };
  const open = (spot, from) => {
    if (from) { opener = from; history.pushState(null, '', markOf(spot)); pushed = true; }
    if (!box.open) { box.showModal(); near.focus({ preventScroll: true }); }
    go(spot);
  };
  const close = () => {
    if (pushed) { pushed = false; history.back(); } else { history.replaceState(null, '', location.pathname); box.close(); }
  };
  const follow = () => {
    const spot = spotOf();
    if (spot) open(spot); else if (box.open) { pushed = false; box.close(); }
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
  near.addEventListener('scroll', () => {
    draw();
    clearTimeout(timer);
    timer = setTimeout(() => { if (box.open) history.replaceState(null, '', markOf(middle())); }, 250);
  }, { passive: true });
  addEventListener('resize', () => { if (box.open) draw(); });
  key.addEventListener('load', () => { if (box.open) draw(); });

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
  const jump = event => { const at = key.getBoundingClientRect(); go([(event.clientX - at.left) / at.width, (event.clientY - at.top) / at.height]); };
  corner.addEventListener('pointerdown', event => { event.preventDefault(); corner.setPointerCapture(event.pointerId); jump(event); });
  corner.addEventListener('pointermove', event => { if (corner.hasPointerCapture(event.pointerId)) jump(event); });
  if (spotOf()) open(spotOf());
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
  const last = stages.length - 1, over = make('img', { alt: '', className: 'stage', hidden: true }), loaded = new Map();
  $('.sheet').append(over);
  const load = number => {
    if (!loaded.has(number)) {
      const stage = make('img', { src: `stages/${String(number).padStart(2, '0')}.webp` });
      loaded.set(number, stage.decode().then(() => stage.src));
    }
    return loaded.get(number);
  };
  let asked = last;
  const { range, say } = slider('Stages', stages.length, async number => {
    asked = number;
    const words = `${number + 1} of ${last + 1}: ${number === last ? 'finished' : stages[number].says}`;
    if (number === last) { say(words); over.hidden = true; return; }
    say(words, ' ', make('code', { textContent: stages[number].by }));
    const source = await load(number).catch(() => null);
    if (asked === number && source) { over.src = source; over.hidden = false; }
  });
  say(`${last + 1} of ${last + 1}: finished`);
  const all = () => stages.slice(0, last).forEach((_, number) => load(number).catch(() => null));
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

markRooms();
if ($('.find')) narrowIndex($('.find'));
if ($('#data')) {
  const data = JSON.parse($('#data').textContent);
  if (data.reading) showReadings(data.reading);
  if (data.stages) showStages(data.stages);
  if (data.size) closeView(data);
}
