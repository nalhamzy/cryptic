// The free 5x5 grids: one on the clue-of-the-day page, six on learn/easy-cryptic-crosswords/. The clues, answers and
// steps are read from the page's own HTML, so the list still works without this script. Progress stays in this browser.
(function () {
  'use strict';
  var setUp = function (host, rows, KEY) {
  if (!host || rows.length !== 6) return;
  var load = function () { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } };
  var save = function () { try { localStorage.setItem(KEY, JSON.stringify(kept)); } catch (e) { /* private mode */ } };
  var kept = load();
  var clues = rows.map(function (li) {
    var c = { li: li, no: li.getAttribute('data-no'), way: li.getAttribute('data-way'), a: li.getAttribute('data-a'), hints: 0, cells: [] };
    var r = +li.getAttribute('data-row'), k = +li.getAttribute('data-col');
    for (var i = 0; i < 5; i++) c.cells.push(c.way === 'down' ? (r + i) + '' + k : r + '' + (k + i));
    c.steps = Array.prototype.map.call(li.querySelectorAll('.steps li'), function (x) { return x.textContent; });
    return c;
  });
  var right = {}, nums = {}, box = {};
  clues.forEach(function (c) {
    c.cells.forEach(function (id, i) { right[id] = c.a.charAt(i); });
    nums[c.cells[0]] = c.no;
  });

  host.className = 'gp';
  host.innerHTML = '<div class="gp-g" role="group" aria-label="5 by 5 crossword grid"></div><p class="gp-c" aria-live="polite"></p>' +
    '<ol class="steps"></ol><div class="row hints"><button type="button" data-g="hint">Hint</button><button type="button" data-g="check">Check letters</button>' +
    '<button type="button" data-g="word">Show this word</button><button type="button" data-g="clear">Start again</button></div><p class="msg" aria-live="polite"></p>';
  var grid = host.querySelector('.gp-g'), line = host.querySelector('.gp-c'), steps = host.querySelector('.steps'), msg = host.querySelector('.msg');
  for (var r = 0; r < 5; r++) {
    for (var k = 0; k < 5; k++) {
      var sq = document.createElement('span'), id = r + '' + k;
      if (right[id]) {
        if (nums[id]) { var n = document.createElement('i'); n.textContent = nums[id]; sq.appendChild(n); }
        var inp = document.createElement('input');
        inp.setAttribute('autocomplete', 'off');
        inp.setAttribute('autocapitalize', 'characters');
        inp.setAttribute('autocorrect', 'off');
        inp.setAttribute('spellcheck', 'false');
        inp.setAttribute('aria-label', 'Row ' + (r + 1) + ', column ' + (k + 1));
        inp.value = kept[id] || '';
        inp.setAttribute('data-id', id);
        box[id] = inp;
        sq.appendChild(inp);
      }
      grid.appendChild(sq);
    }
  }

  var now = clues[0], at = now.cells[0];
  var through = function (id) { return clues.filter(function (c) { return c.cells.indexOf(id) !== -1; }); };
  var paint = function () {
    Object.keys(box).forEach(function (id) { box[id].classList.toggle('on', now.cells.indexOf(id) !== -1); });
    line.textContent = now.no + ' ' + now.way + ': ';
    Array.prototype.forEach.call(now.li.querySelector('.ct').childNodes, function (x, i) { if (i) line.appendChild(x.cloneNode(true)); });
    line.querySelector('.gd').classList.toggle('on', now.hints > 0);
    steps.innerHTML = '';
    now.steps.slice(0, now.hints).forEach(function (t) { var li = document.createElement('li'); li.textContent = t; steps.appendChild(li); });
  };
  var go = function (c, id) {
    now = c; at = id || c.cells.filter(function (x) { return !box[x].value; })[0] || c.cells[0];
    paint();
    if (document.activeElement !== box[at]) box[at].focus({ preventScroll: true });
    box[at].select();
  };
  var put = function (id, ch) {
    box[id].value = ch;
    box[id].classList.remove('bad');
    if (ch) kept[id] = ch; else delete kept[id];
    save();
  };
  var full = function () {
    var ids = Object.keys(box);
    if (ids.some(function (id) { return !box[id].value; })) return;
    var ok = ids.every(function (id) { return box[id].value === right[id]; });
    msg.className = ok ? 'msg ok' : 'msg';
    msg.textContent = ok ? 'Solved. That is a whole cryptic crossword. Open any clue below to see how it works.' : 'The grid is full, but something is wrong. Press “Check letters”.';
    if (ok && window.gtag) window.gtag('event', 'grid_solved', { grid: KEY });
  };
  var step = function (d) {
    var i = now.cells.indexOf(at) + d;
    if (i >= 0 && i < 5) go(now, now.cells[i]);
  };

  grid.addEventListener('mousedown', function (e) { // a second tap on the same square changes direction
    var id = e.target.getAttribute && e.target.getAttribute('data-id');
    if (!id) return;
    e.preventDefault();
    var opts = through(id), keep = opts.indexOf(now) !== -1;
    if (id === at && document.activeElement === box[id] && opts.length > 1) go(opts[0] === now ? opts[1] : opts[0], id);
    else go(keep ? now : opts[0], id);
  });
  grid.addEventListener('focusin', function (e) { // keyboard (Tab)
    var id = e.target.getAttribute('data-id');
    if (id && id !== at) { at = id; if (through(id).indexOf(now) === -1) now = through(id)[0]; paint(); }
  });
  grid.addEventListener('input', function (e) {
    var id = e.target.getAttribute('data-id'), ch = e.target.value.toUpperCase().replace(/[^A-Z]/g, '').slice(-1);
    msg.textContent = '';
    put(id, ch);
    if (ch) { if (now.cells.indexOf(id) < 4) step(1); full(); }
  });
  grid.addEventListener('keydown', function (e) {
    var id = e.target.getAttribute('data-id'), move = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[e.key];
    if (e.key === 'Backspace' && !box[id].value) { e.preventDefault(); step(-1); put(at, ''); return; }
    if (!move) return;
    e.preventDefault();
    for (var r = +id.charAt(0) + move[0], k = +id.charAt(1) + move[1]; r >= 0 && r < 5 && k >= 0 && k < 5; r += move[0], k += move[1]) {
      var to = r + '' + k;
      if (box[to]) {
        var way = move[0] ? 'down' : 'across', opts = through(to);
        go(opts.filter(function (c) { return c.way === way; })[0] || opts[0], to);
        return;
      }
    }
  });
  rows.forEach(function (li, i) {
    li.querySelector('.ct').addEventListener('click', function () { go(clues[i]); host.scrollIntoView({ block: 'center' }); });
  });
  host.querySelector('.hints').addEventListener('click', function (e) {
    var what = e.target.getAttribute && e.target.getAttribute('data-g');
    if (!what) return;
    msg.className = 'msg';
    msg.textContent = '';
    if (what === 'hint') { // the last step spells out the answer, so hints stop one short of it
      if (now.hints < now.steps.length - 1) { now.hints++; paint(); } else msg.textContent = 'That is every hint before the answer.';
    } else if (what === 'check') {
      var filled = 0, bad = 0;
      Object.keys(box).forEach(function (id) {
        if (!box[id].value) return;
        filled++;
        var wrong = box[id].value !== right[id];
        if (wrong) bad++;
        box[id].classList.toggle('bad', wrong);
      });
      msg.textContent = !filled ? 'Nothing to check yet.' : bad ? bad + (bad === 1 ? ' letter is' : ' letters are') + ' wrong, marked in red.' : 'All correct so far.';
      if (!bad) full();
    } else if (what === 'word') {
      now.cells.forEach(function (id) { put(id, right[id]); });
      now.hints = now.steps.length;
      paint();
      full();
    } else {
      Object.keys(box).forEach(function (id) { put(id, ''); });
      clues.forEach(function (c) { c.hints = 0; });
      now = clues[0]; at = now.cells[0];
      paint();
    }
  });
  paint();
  };

  var list = function (root) { return Array.prototype.slice.call(root.querySelectorAll('.gclues > li')); };
  var many = document.querySelectorAll('.puzzle');
  if (!many.length) setUp(document.getElementById('play'), list(document), 'grid.1');
  Array.prototype.forEach.call(many, function (s) { setUp(s.querySelector('.play'), list(s), s.getAttribute('data-grid')); });
})();
