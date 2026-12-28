// Walk the built gallery as a visitor would, and say what does not hold.
//
//   uv run --group docs mkdocs build --strict -d OUT/pyntpot
//   python -m http.server 8741 --bind 127.0.0.1 --directory OUT
//   NODE_PATH=$(npm root -g) node specs/040-inspiring-gallery/walk.js http://127.0.0.1:8741/pyntpot/ [FOLDER FOR PICTURES]
//
// Every request that is not to that server is refused, a file's too, and listed at the end: the site's own theme asks another
// site for the number of stars, and the hung pages must ask for nothing. What needs a sheet at full size, stages or readings is
// walked on the first picture that has them, and named as not walked when none has. It ends with 1 when anything does not hold.
'use strict';
const { chromium } = require('playwright');
const ROOT = process.argv[2], SHOTS = process.argv[3];
const FRONT = ROOT + 'pictures/';
const SIZES = {
  desktop: { viewport: { width: 1440, height: 900 } },
  tablet: { viewport: { width: 820, height: 1180 }, hasTouch: true },
  phone: { viewport: { width: 360, height: 740 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 },
};
let bad = 0;
const refused = new Set(), refusedHere = new Set(), skipped = [];
const ok = (what, yes, more = '') => { if (!yes) bad++; console.log(yes ? 'ok  ' : 'FAIL', what, more); };
const short = address => address.replace(ROOT, '');

let browser;
async function visitor(options) {
  const context = await browser.newContext(options);
  await context.route('**/*', route => {
    const address = route.request().url();
    if (address.startsWith(ROOT)) return route.continue();
    refused.add(address);
    if (route.request().frame().url().startsWith(FRONT)) refusedHere.add(address);
    return route.abort();
  });
  context.on('page', page => {
    page.on('pageerror', error => ok('no error in the script', false, `${short(page.url())} ${error.message}`));
    page.on('response', response => { if (response.status() >= 400) ok('no missing file', false, short(response.url())); });
  });
  return [context, await context.newPage()];
}
const shoot = async (page, name) => { if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` }); };
const active = page => page.evaluate(() => { const e = document.activeElement; return `${e.tagName}#${e.id}.${e.className} ${(e.textContent || '').trim().slice(0, 40)}`; });
const place = page => page.evaluate(() => { const e = document.querySelector('.near'); return [Math.round(e.scrollLeft), Math.round(e.scrollTop)]; });
// The close view: how many pixels of the window one of the sheet's takes, whether the whole sheet is in the window, whether
// the small picture that shows where you are is there, and the spot of the sheet that is under a point of the window.
const view = (page, at = [0, 0]) => page.evaluate(([x, y]) => {
  const near = document.querySelector('.near'), whole = near.firstElementChild, sheet = whole.getBoundingClientRect();
  const { size } = JSON.parse(document.querySelector('#data').textContent);
  return {
    scale: sheet.width / size[0], even: Math.abs(sheet.width / size[0] - sheet.height / size[1]) < .002,
    all: sheet.left >= 0 && sheet.top >= 0 && sheet.right <= innerWidth && sheet.bottom <= innerHeight,
    centred: Math.abs(sheet.left + sheet.right - near.clientWidth) < 3 && Math.abs(sheet.top + sheet.bottom - near.clientHeight) < 3,
    key: document.querySelector('.key').offsetWidth > 0, under: [(x - sheet.left) / sheet.width, (y - sheet.top) / sheet.height],
  };
}, at);
const shut = async page => !(await page.$('dialog[open]'));
const settle = (page, ms = 400) => page.waitForTimeout(ms);

// Every hung page, by following links from the first, with what is on each.
async function find() {
  const [context, page] = await visitor(SIZES.desktop), found = new Map(), left = [FRONT];
  while (left.length) {
    const address = left.pop();
    if (found.has(address)) continue;
    await page.goto(address, { waitUntil: 'domcontentloaded' });
    const [links, has] = await page.evaluate(() => [
      [...document.querySelectorAll('a[href]')].map(a => a.href.split('#')[0]),
      JSON.parse(document.querySelector('#data')?.textContent ?? '{}'),
    ]);
    found.set(address, has);
    left.push(...links.filter(link => link.startsWith(FRONT) && link.endsWith('/') && !found.has(link)));
  }
  await context.close();
  return found;
}
const first = (pages, key, what) => {
  const held = [...pages].find(([, has]) => has[key]);
  if (!held) skipped.push(what);
  return held?.[0];
};

async function firstScreen() {
  const [context, page] = await visitor(SIZES.desktop);
  await page.goto(FRONT);
  const [wide, name] = await page.evaluate(() => [document.querySelector('.wall img').getBoundingClientRect().width, document.querySelector('.room-head h2').getBoundingClientRect().bottom]);
  ok('the first picture is as wide as the window', wide === 1440, wide);
  ok('the first room is named on the first screen', name < 900, Math.round(name));
  await page.click('header .mark');
  ok('the way out leads to the site\'s home', page.url() === ROOT, short(page.url()));
  await context.close();
}

async function byKeyboard(closer) {
  const [context, page] = await visitor(SIZES.desktop), key = name => page.keyboard.press(name);
  await page.goto(FRONT);
  await key('Tab');
  ok('the first Tab is the way past the bar', /skip/.test(await active(page)));
  for (let n = 0; n < 40 && !/^A#\.? *$/.test(await active(page)); n++) await key('Tab');
  const ring = await page.evaluate(() => getComputedStyle(document.activeElement).outlineWidth);
  ok('Tab comes to a picture, and it is ringed', ring === '3px', ring);
  if (!closer) return context.close();
  const room = closer.replace(/[^/]+\/$/, '');
  await page.goto(room);
  const link = page.locator(`figure a[href="${closer.slice(room.length)}"]`).first();
  await link.focus();
  await settle(page);
  const before = await page.evaluate(() => scrollY);
  await key('Enter');
  await page.waitForURL(closer);
  let tabs = 0;
  while (tabs++ < 20 && !/#plate/.test(await active(page))) await key('Tab');
  ok('Enter opens a picture, and Tab comes to it there', /#plate/.test(await active(page)), `${tabs} tabs`);
  await key('Enter');
  await page.waitForSelector('dialog[open]');
  await settle(page);
  const from = await place(page);
  for (const way of ['ArrowRight', 'ArrowDown']) for (let n = 0; n < 4; n++) { await key(way); await page.waitForTimeout(80); }
  await settle(page, 700);
  const to = await place(page), shared = page.url();
  ok('Enter on it opens the close view, and the arrows move the sheet', to[0] > from[0] && to[1] > from[1], `${from} -> ${to}`);
  ok('the spot is in the address', /#at-\d+-\d+$/.test(shared), short(shared));
  await shoot(page, 'near');
  await key('Escape');
  await settle(page);
  ok('Escape shuts it, and the focus is back on the picture', await shut(page) && /#plate/.test(await active(page)), await active(page));
  ok('and the address is the page\'s own', page.url() === closer, short(page.url()));
  await page.goBack();
  await settle(page, 700);
  const after = await page.evaluate(() => scrollY);
  ok('Back is to the same place on the wall', page.url() === room && Math.abs(after - before) < 40, `${before} -> ${after}`);
  const other = await context.newPage();
  await other.goto(shared);
  await other.waitForSelector('dialog[open]');
  await settle(other);
  const there = await place(other);
  ok('a shared spot opens at that spot', Math.abs(there[0] - to[0]) < 40 && Math.abs(there[1] - to[1]) < 40, `${there}`);
  await other.keyboard.press('Escape');
  await settle(other);
  ok('and shuts without leaving the page', await shut(other) && other.url() === closer);
  await context.close();
}

async function zoom(closer) {
  const [context, page] = await visitor(SIZES.desktop), key = name => page.keyboard.press(name), at = [500, 300];
  await page.goto(closer);
  await page.click('text=Look closer');
  await page.waitForSelector('dialog[open]');
  await settle(page);
  const full = await view(page);
  ok('it opens at full size, with the small picture', Math.abs(full.scale - 1) < .001 && full.key, full.scale);
  await page.mouse.move(...at);
  const before = await view(page, at);
  for (let n = 0; n < 3; n++) { await page.mouse.wheel(0, -120); await page.waitForTimeout(60); }
  const after = await view(page, at);
  ok('the wheel enlarges it past full size', after.scale > 1.4 && after.even, after.scale.toFixed(2));
  ok('about the spot under the pointer', after.under.every((share, n) => Math.abs(share - before.under[n]) < .002), `${before.under} -> ${after.under}`);
  await settle(page, 700);
  const shared = page.url();
  ok('how near it is is in the address', /#at-\d+-\d+-\d+$/.test(shared), short(shared));
  await shoot(page, 'near-enlarged');
  for (let n = 0; n < 12; n++) await key('+');
  const most = await view(page);
  ok('+ goes on to four times full size, and no nearer', Math.abs(most.scale - 4) < .001, most.scale);
  for (let n = 0; n < 16; n++) await key('-');
  await settle(page);
  const least = await view(page);
  ok('- comes out to the whole sheet, in the middle of the window', least.all && least.centred && least.even, JSON.stringify(least));
  ok('and there the small picture is gone', !least.key);
  await shoot(page, 'near-whole');
  await page.setViewportSize({ width: 900, height: 700 });
  await settle(page);
  const smaller = await view(page);
  ok('a window made smaller still has the whole sheet', smaller.all && smaller.centred && !smaller.key, JSON.stringify(smaller));
  await page.setViewportSize(SIZES.desktop.viewport);
  await settle(page);
  await page.click('dialog button[aria-label="Zoom in"]');
  const once = await view(page);
  ok('the button enlarges it, and the small picture is back', once.scale > least.scale * 1.2 && once.key === !once.all, once.scale.toFixed(2));
  for (let n = 0; n < 12 && (await view(page)).scale < 1; n++) await page.click('dialog button[aria-label="Zoom in"]');
  ok('and stops at full size on the way', Math.abs((await view(page)).scale - 1) < .001, (await view(page)).scale);
  await page.keyboard.press('ArrowRight');
  await page.waitForTimeout(200);
  ok('the arrows still move the sheet after a click on a button', (await place(page))[0] > 0);
  await key('0');
  ok('0 is the whole sheet', (await view(page)).all);
  await page.mouse.dblclick(...at);
  await settle(page);
  ok('a double click goes nearer', (await view(page)).scale > least.scale * 1.5);
  await key('Escape');
  const other = await context.newPage();
  await other.goto(shared);
  await other.waitForSelector('dialog[open]');
  await settle(other);
  const there = await view(other, [720, 450]);
  ok('a shared spot opens as near as it was', Math.abs(there.scale - after.scale) < .01, there.scale.toFixed(2));
  await other.goto(closer + '#at-30-40');
  await other.reload();
  await settle(other);
  ok('a spot shared before there was a zoom opens at full size', Math.abs((await view(other)).scale - 1) < .001);
  await context.close();
}

async function sliders(staged, read) {
  const [context, page] = await visitor(SIZES.desktop);
  if (staged) {
    await page.goto(staged);
    const range = page.locator('#at-stages'), says = page.locator('output[for="at-stages"]');
    const before = () => page.evaluate(() => performance.getEntriesByType('resource').filter(each => each.name.includes('/stages/') && each.responseEnd).length);
    for (let waited = 0; waited < 8000 && (await before()) < Number(await range.getAttribute('max')); waited += 200) await page.waitForTimeout(200);
    ok('every stage is there before the slider is touched', (await before()) === Number(await range.getAttribute('max')), `${await before()} of ${await range.getAttribute('max')}`);
    ok('the stages begin at the finished sheet', /finished/.test(await says.textContent()), await says.textContent());
    await range.focus();
    for (let n = 0; n < 2; n++) await page.keyboard.press('ArrowLeft');
    await page.locator('.stage').waitFor();
    ok('an arrow steps back, and says what was painted', /^\d+ of \d+: \w+/.test(await says.textContent()), await says.textContent());
    ok('and says it to a screen reader', await range.getAttribute('aria-valuetext') !== null, await range.getAttribute('aria-valuetext'));
    const [over, under] = [await page.locator('.stage').boundingBox(), await page.locator('#plate img').boundingBox()];
    ok('a stage lies exactly on the picture', ['x', 'y', 'width', 'height'].every(side => Math.abs(over[side] - under[side]) < 1));
    await shoot(page, 'stage');
    await page.keyboard.press('End');
    await settle(page);
    ok('End is the finished picture again', await page.locator('.stage').isHidden());
  }
  if (read) {
    await page.goto(read);
    const held = await page.evaluate(() => JSON.parse(document.querySelector('#data').textContent).reading);
    const says = page.locator('.tool output').first(), sheet = await page.locator('.sheet').boundingBox();
    const { box: [left, top, right, bottom], says: words } = held.marks[2];
    await page.mouse.move(sheet.x + sheet.width * (left + right) / 2, sheet.y + sheet.height * (top + bottom) / 2);
    await settle(page);
    ok('pointing at a mark reads it', await says.textContent() === words, await says.textContent());
    await page.locator('.tool input').first().focus();
    await page.keyboard.press('Home');
    ok('and so does the slider', await says.textContent() === held.marks[0].says, await says.textContent());
    ok('the table has every reading', await page.locator('.figures tbody tr').count() === held.marks.length);
    await shoot(page, 'reading');
  }
  await context.close();
}

async function index(pictures) {
  const [context, page] = await visitor(SIZES.desktop), shown = page.locator('[data-find]:visible');
  await page.goto(FRONT + 'by-room/');
  ok('the index has every picture', await shown.count() === pictures, await shown.count());
  await page.fill('#find', 'moon');
  await settle(page, 150);
  const some = await shown.count();
  ok('typing narrows it, and it is in the address', some > 0 && some < pictures && page.url().endsWith('?find=moon'), await page.textContent('.find output'));
  await shown.first().locator('a').click();
  await page.waitForURL(address => !address.href.includes('by-room'));
  await page.goBack();
  await settle(page);
  ok('Back finds it as it was', await page.inputValue('#find') === 'moon' && await shown.count() === some);
  await page.fill('#find', 'zzz');
  ok('nothing found says so', await page.textContent('.find output') === 'None' && await shown.count() === 0);
  await context.close();
}

// What is the same for every page, at each size.
const LOOK = () => {
  const boxOf = element => element.getBoundingClientRect();
  const name = element => `${element.tagName.toLowerCase()}.${element.className} "${(element.textContent || element.alt || '').trim().slice(0, 24)}"`;
  const seen = element => element.offsetParent && !element.closest('.skip, .unseen, dialog') && boxOf(element).width > 0;
  const blocks = [...document.querySelectorAll('main img:not(.stage), figcaption, h1, h2, .intro, .more, .onward, .tool, .label > *, .jump, .ways, .find, .how > p, .smalls cite, .smalls li > span, .next a')].filter(seen);
  const lapped = [];
  blocks.forEach((one, at) => {
    for (const two of blocks.slice(at + 1)) {
      if (one.contains(two) || two.contains(one)) continue;
      const [a, b] = [boxOf(one), boxOf(two)];
      if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) lapped.push(`${name(one)} on ${name(two)}`);
    }
  });
  const targets = [...document.querySelectorAll('a, button, input, summary')].filter(seen);
  const pressed = targets.filter(each => each.matches('button, input, summary, header a'));
  return {
    wider: document.documentElement.scrollWidth - innerWidth,
    lapped,
    // A link in a line of text is as high as the line.
    small: targets.filter(each => !each.closest('p, .yourself li, footer') && !each.querySelector('img') && boxOf(each).height < 24).map(name),
    low: pressed.filter(each => boxOf(each).height < 44).map(each => `${name(each)} ${Math.round(boxOf(each).height)}`),
    moving: document.getAnimations().length + [...document.querySelectorAll('*')].filter(each => { const style = getComputedStyle(each); return style.animationName !== 'none' || style.transitionDuration !== '0s'; }).length,
    // A detail is drawn a pixel of its file to a pixel of the page, and its window is never larger than the file.
    details: [...document.querySelectorAll('.detail img')].filter(each => getComputedStyle(each).objectFit !== 'none' || boxOf(each).width > each.width + .5 || boxOf(each).width > each.getAttribute('width') || boxOf(each).height > each.getAttribute('height')).map(name),
  };
};
async function everyPage(pages) {
  for (const [size, options] of Object.entries(SIZES)) {
    const [context, page] = await visitor(options), wrong = {};
    for (const address of pages.keys()) {
      await page.goto(address, { waitUntil: 'domcontentloaded' });
      for (const [what, held] of Object.entries(await page.evaluate(LOOK))) {
        if (Array.isArray(held) ? held.length : held > 0) (wrong[what] ??= []).push(`${short(address)} ${Array.isArray(held) ? held.slice(0, 2).join(', ') : held}`);
      }
    }
    const says = { wider: 'none is wider than the window', lapped: 'nothing lies on anything else', small: 'no target is under 24 pixels', low: 'bar, buttons and sliders are 44 pixels high', moving: 'nothing is set to move, with motion allowed', details: 'details are at actual size' };
    for (const [what, words] of Object.entries(says)) ok(`${size}, ${pages.size} pages: ${words}`, !wrong[what], (wrong[what] ?? []).slice(0, 4).join('; '));
    await context.close();
  }
}

async function shifts(addresses) {
  for (const [size, options] of Object.entries(SIZES)) {
    const [context, page] = await visitor(options);
    await page.addInitScript(() => {
      window.shifted = [];
      new PerformanceObserver(list => { for (const entry of list.getEntries()) window.shifted.push([entry.value, entry.sources.map(source => source.node?.className || source.node?.nodeName)]); }).observe({ type: 'layout-shift', buffered: true });
    });
    for (const address of addresses) {
      await page.goto(address);
      for (let y = 0, high = await page.evaluate(() => document.documentElement.scrollHeight); y < high; y += 700) { await page.evaluate(to => scrollTo(0, to), y); await page.waitForTimeout(40); }
      await settle(page);
      const moved = await page.evaluate(() => window.shifted);
      const sum = moved.reduce((all, [value]) => all + value, 0);
      ok(`${size}: nothing jumps as it loads, ${short(address)}`, sum < 0.005, sum ? `${sum.toFixed(4)} ${JSON.stringify(moved.slice(0, 2))}` : '');
    }
    await context.close();
  }
}

async function byThumb(closer) {
  const [context, page] = await visitor({ ...SIZES.phone, viewport: { width: 390, height: 844 } });
  await page.goto(closer);
  await page.tap('#plate');
  await page.waitForSelector('dialog[open]');
  await settle(page, 600);
  const from = await place(page), hand = await context.newCDPSession(page);
  const touch = async path => {
    for (const [at, points] of path.entries()) { await hand.send('Input.dispatchTouchEvent', { type: at ? 'touchMove' : 'touchStart', touchPoints: points.map(([x, y], id) => ({ x, y, id })) }); await page.waitForTimeout(16); }
    await hand.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    await settle(page, 700);
  };
  await touch(Array.from({ length: 20 }, (_, n) => [[300 - n * 10, 600 - n * 10]]));
  const to = await place(page);
  ok('a thumb drags the sheet', to[0] > from[0] + 50 && to[1] > from[1] + 50, `${from} -> ${to}`);
  await shoot(page, 'near-phone');
  await touch(Array.from({ length: 14 }, (_, n) => [[175 - n * 5, 400], [215 + n * 5, 400]]));
  const pinched = await view(page), glass = await page.evaluate(() => visualViewport.scale);
  ok('two fingers enlarge it, and not the page', pinched.scale > 1.4 && glass === 1, `${pinched.scale.toFixed(2)}, page ${glass}`);
  for (let n = 0; n < 5; n++) await touch(Array.from({ length: 24 }, (_, at) => [[60 + at * 5, 400], [330 - at * 5, 400]]));
  const out = await view(page);
  ok('two fingers bring it out to the whole sheet, without the small picture', out.all && out.centred && !out.key, JSON.stringify(out));
  await shoot(page, 'near-phone-whole');
  await page.tap('dialog button:text-is("Close")');
  await settle(page);
  ok('Close shuts it by thumb', await shut(page));
  await context.close();
}

// A server that is slow, and that drops what it is asked for, as GitHub's is now and then. The first time each picture is asked for
// it is lost, by turns: an error, a broken connection, and nothing at all for as long as the page is open.
async function slowServer(closer, staged) {
  const lost = [route => route.fulfill({ status: 503, body: 'busy' }), route => route.abort('connectionreset'), () => {}];
  const visit = async options => {
    const context = await browser.newContext(options), asked = new Map();
    await context.route(address => !address.href.startsWith(ROOT), route => route.abort());
    await context.route(/\.webp$/, route => {
      const address = route.request().url(), before = asked.get(address) ?? 0;
      asked.set(address, before + 1);
      return before ? route.continue() : lost[asked.size % lost.length](route);
    });
    return [context, await context.newPage(), asked];
  };
  // Every picture that is in sight and is not there, once they have had time to come.
  const missing = async (page, within, ms = 25000) => {
    const gone = () => page.evaluate(within => [...document.querySelectorAll(within)].filter(each => {
      const box = each.getBoundingClientRect();
      return box.width > 0 && box.bottom > 0 && box.top < innerHeight && box.right > 0 && box.left < innerWidth && !(each.complete && each.naturalWidth);
    }).map(each => each.getAttribute('src')), within);
    for (let waited = 0; waited < ms && (await gone()).length; waited += 500) await page.waitForTimeout(500);
    return gone();
  };
  const walls = async address => {
    const [context, page, asked] = await visit(SIZES.desktop);
    await page.goto(address, { waitUntil: 'commit' });
    await page.waitForSelector('footer');
    await page.evaluate(() => scrollTo(0, 500));
    const gone = await missing(page, 'main img');
    ok(`a slow server: every picture in sight comes, ${short(address)}`, !gone.length, `${gone.length} missing of ${asked.size} asked for ${gone.slice(0, 3)}`);
    ok('and none is asked for over and over', Math.max(...asked.values()) <= 4, Math.max(...asked.values()));
    await context.close();
  };
  const near = async () => {
    const [context, page, asked] = await visit(SIZES.desktop);
    await page.goto(closer, { waitUntil: 'commit' });
    await page.waitForSelector('.act button');
    await page.click('text=Look closer');
    await page.waitForTimeout(600);
    const torn = await page.evaluate(() => [...document.querySelectorAll('.near img')].filter(each => !each.naturalWidth && getComputedStyle(each).visibility !== 'hidden').length);
    ok('a slow server: a piece that has not come lets the picture behind it show', !torn, `${torn} show as broken`);
    const gone = await missing(page, '.near img');
    const tiles = await page.evaluate(() => document.querySelectorAll('.near img').length);
    ok('a slow server: every piece of the close view comes', tiles > 3 && !gone.length, `${gone.length} missing of ${tiles}, ${asked.size} asked for`);
    await context.close();
  };
  const stage = async () => {
    const [context, page] = await visit(SIZES.desktop), says = page.locator('output[for="at-stages"]');
    await page.goto(staged, { waitUntil: 'commit' });
    await page.locator('#at-stages').focus();
    for (let n = 0; n < 3; n++) {
      await page.keyboard.press('ArrowLeft');
      if (n) continue;
      ok('a slow server: the slider says that a stage is still loading', /still loading/.test(await says.textContent()), await says.textContent());
    }
    const number = Number(await page.locator('#at-stages').inputValue()), file = `stages/${String(number).padStart(2, '0')}.webp`;
    const came = await page.waitForFunction(file => { const over = document.querySelector('.stage'); return over?.naturalWidth > 0 && !over.hidden && over.src.endsWith(file); }, file, { timeout: 25000 }).then(() => true, () => false);
    ok('a slow server: the stage that the slider is at comes', came, file);
    ok('and it no longer says that it is loading', !/still loading/.test(await says.textContent()), await says.textContent());
    await context.close();
  };
  // Nothing comes at all: each picture still has its place, so that nothing jumps when it does.
  const nothing = async address => {
    const [context, page] = await visit(SIZES.desktop);
    await context.unroute(/\.webp$/);
    await context.route(/\.webp$/, () => {});
    await page.goto(address, { waitUntil: 'commit' });
    await page.waitForSelector('footer');
    await page.waitForTimeout(400);
    const flat = await page.evaluate(() => [...document.querySelectorAll('main img')].filter(each => { const box = each.getBoundingClientRect(); return box.width < 20 || box.height < 20; }).length);
    ok(`with no picture there, each has its place, ${short(address)}`, !flat, `${flat} have none`);
    await context.close();
  };
  await Promise.all([walls(FRONT), walls(FRONT + 'natural-history/'), closer && near(), staged && stage(), ...['', 'by-room/', 'atlas/'].map(each => nothing(FRONT + each)), closer && nothing(closer)]);
}

async function withoutScript(pages, pictures) {
  const [context, page] = await visitor({ ...SIZES.desktop, javaScriptEnabled: false });
  const picture = [...pages.keys()].find(each => /pictures\/[^/]+\/[^/]+\/$/.test(each));
  await page.goto(picture);
  await shoot(page, 'no-script');
  ok('script off: no dead control', await page.locator('button:visible, input:visible').count() === 0);
  await page.click('#plate');
  ok('script off: the picture leads to its file', /\.webp$/.test(page.url()), short(page.url()));
  await page.goto(FRONT + 'by-room/');
  ok('script off: the index is whole', await page.locator('[data-find]:visible').count() === pictures);
  await context.close();
}

async function fromTheSite() {
  const [context, page] = await visitor({ ...SIZES.desktop, colorScheme: 'dark' });
  await page.goto(FRONT);
  const [wall, scheme] = await page.evaluate(() => { const style = getComputedStyle(document.body); return [style.backgroundColor, style.colorScheme]; });
  ok('the wall is as pale in the dark scheme', wall === 'rgb(245, 244, 241)' && scheme === 'light', `${wall} ${scheme}`);
  await page.goto(ROOT);
  await page.click('.md-search__input');
  await page.keyboard.type('Dog rose', { delay: 40 });
  const result = page.locator('.md-search-result__link', { hasText: 'The dog rose' }).first();
  await result.click();
  await page.waitForURL(/pictures/);
  await settle(page);
  const [ident, top] = await page.evaluate(() => { const to = document.getElementById(location.hash.slice(1).split('?')[0]); return [to?.id, to?.getBoundingClientRect().top]; });
  ok('a search result leads to its picture on the wall', ident !== undefined && top >= 0 && top < 900, `${short(page.url())} at ${Math.round(top)}`);
  await page.goto(ROOT);
  await page.locator('nav a[href="pictures/"]').first().click();
  await page.waitForURL(FRONT);
  ok('the site\'s own list of pages leads to the hung gallery', await page.locator('.wall').count() > 0);
  await context.close();
}

(async () => {
  if (!ROOT?.startsWith('http://127.0.0.1')) throw new Error('give the address of the site on a server of your own, with a / at its end');
  browser = await chromium.launch();
  const pages = await find();
  const single = [...pages.keys()].filter(each => /pictures\/[^/]+\/[^/]+\/$/.test(each)), rooms = pages.size - single.length - 3;
  console.log(`${pages.size} hung pages: ${single.length} pictures in ${rooms} rooms`);
  const closer = first(pages, 'size', 'the close view'), staged = first(pages, 'stages', 'the stages'), read = first(pages, 'reading', 'the readings');
  await firstScreen();
  await byKeyboard(closer);
  if (closer) await zoom(closer);
  await sliders(staged, read);
  await index(single.length);
  await everyPage(pages);
  await shifts([FRONT, FRONT + 'atlas/', closer, staged, read, FRONT + 'by-room/'].filter(Boolean));
  if (closer) await byThumb(closer);
  await slowServer(closer, staged);
  await withoutScript(pages, single.length);
  await fromTheSite();
  ok('the hung pages ask nothing of another site', !refusedHere.size, [...refusedHere].join(' '));
  console.log(`refused, all from the site's own theme: ${[...refused].join(' ') || 'nothing'}`);
  if (skipped.length) console.log(`not walked, as no picture has it here: ${skipped.join(', ')}`);
  console.log(bad ? `${bad} to mend` : 'all well');
  await browser.close();
  process.exitCode = bad ? 1 : 0;
})();
