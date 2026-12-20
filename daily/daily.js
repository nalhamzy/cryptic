// Cryptic clue of the day: the same checked clue for every visitor on a given (local) date.
// Check an answer, take one hint at a time, share the result. Progress stays in this browser.
(function () {
  'use strict';
  var me = document.currentScript;
  var host = document.getElementById('today');
  if (!host || !me) return;
  var SITE = 'https://nalhamzy.github.io/cryptic/daily/';
  var css = [
    '.dq{margin:16px 0;background:var(--dq-card,#FFFDF8);color:var(--dq-ink,#181710);border:1px solid var(--dq-line,#e3dccd);border-left:4px solid #942A3C;border-radius:14px;padding:16px 18px;text-align:left}',
    '@media (prefers-color-scheme:dark){.dq{--dq-card:#1a1d24;--dq-ink:#F2F1EC;--dq-line:#2c303a;--dq-mute:#a9a69c;--dq-hl:#5a4a1c;--dq-ok:#7fd1a4;--dq-acc:#e07a8c}}',
    '.dq-k{margin:0 0 6px;color:var(--dq-acc,#942A3C);font:700 13px/1.4 -apple-system,"Segoe UI",Roboto,sans-serif;letter-spacing:.08em;text-transform:uppercase}',
    '.dq-c{font:24px/1.4 Georgia,"Times New Roman",serif;margin:0 0 12px}',
    '.dq-e{color:var(--dq-mute,#5e5a4e);font-size:19px;white-space:nowrap}',
    '.dq.dq-def .dq-d{text-decoration:underline;text-decoration-color:var(--dq-acc,#942A3C);text-decoration-thickness:2px;text-underline-offset:4px;background:var(--dq-hl,#FFE7A3);border-radius:3px}',
    '.dq-r{display:flex;gap:8px;flex-wrap:wrap;align-items:center}',
    '.dq input{flex:1 1 160px;min-width:0;font:600 18px ui-monospace,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;padding:9px 12px;border:1px solid var(--dq-line,#e3dccd);border-radius:10px;background:transparent;color:inherit}',
    '.dq button{font:600 16px -apple-system,"Segoe UI",Roboto,sans-serif;cursor:pointer;border-radius:10px;padding:9px 14px;border:1px solid var(--dq-acc,#942A3C);background:var(--dq-acc,#942A3C);color:#fff}',
    '.dq .dq-h button{background:transparent;color:var(--dq-acc,#942A3C);font-size:15px;padding:6px 12px}',
    '.dq-h{margin-top:8px}',
    '.dq-m{margin:8px 0 0;font-weight:600;min-height:1.4em}',
    '.dq-m.ok{color:var(--dq-ok,#1f6b45)}',
    '.dq ol{margin:8px 0 0;padding-left:22px}',
    '.dq li{display:none;margin:2px 0}.dq li.on{display:list-item}',
    '.dq-a{font:700 22px/1.2 ui-monospace,Consolas,monospace;letter-spacing:.18em;color:var(--dq-ok,#1f6b45);margin:8px 0 0}',
    '.dq-s{font-size:14px;color:var(--dq-mute,#5e5a4e);font-style:italic;margin:6px 0 0}',
    '.dq.solved{border-left-color:var(--dq-ok,#1f6b45)}',
    '.dq-done{margin-top:12px;padding-top:12px;border-top:1px solid var(--dq-line,#e3dccd)}',
    '.dq-y{margin-top:10px;font-size:15px;color:var(--dq-mute,#5e5a4e)}',
    '.dq-y summary{cursor:pointer}',
    '.dq [hidden]{display:none!important}'
  ].join('');
  var st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

  var esc = function (s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
  };
  var clean = function (s) { return (s || '').toUpperCase().replace(/[^A-Z]/g, ''); };
  var load = function (k, d) { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } };
  var save = function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } };

  fetch(new URL('clues.json', me.src)).then(function (r) { return r.json(); }).then(function (data) {
    var p = data.start.split('-');
    var start = new Date(+p[0], +p[1] - 1, +p[2]);
    var now = new Date();
    var today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var day = Math.max(0, Math.round((today - start) / 86400000));
    var n = data.clues.length;
    var c = data.clues[day % n];
    var num = day + 1;
    var key = 'dq.' + num;
    var s = load(key, { hints: 0, solved: false, shown: false });
    var clueText = c.parts.join('');

    var steps = c.steps.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('');
    var dateLabel = today.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' });
    host.innerHTML =
      '<div class="dq"><p class="dq-k">Clue No. ' + num + ' · ' + esc(dateLabel) + '</p>' +
      '<p class="dq-c">' + esc(c.parts[0]) + '<span class="dq-d">' + esc(c.parts[1]) + '</span>' + esc(c.parts[2]) +
      ' <span class="dq-e">' + esc(c.en) + '</span></p>' +
      '<form class="dq-r"><label style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)" for="dq-in">Your answer</label>' +
      '<input id="dq-in" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="' + (c.a.length + 4) +
      '" placeholder="' + new Array(c.a.length + 1).join('_ ') + '"><button>Check</button></form>' +
      '<p class="dq-m" aria-live="polite"></p>' +
      '<div class="dq-r dq-h"><button type="button" data-h="step">Hint</button>' +
      '<button type="button" data-h="all">Show the answer</button></div>' +
      '<ol>' + steps + '</ol><p class="dq-a" hidden>' + esc(c.answer) + '</p>' +
      '<p class="dq-s" hidden>The surface: ' + esc(c.surface) + '</p>' +
      '<div class="dq-done" hidden></div></div>';
    var past = document.getElementById('past');
    if (past) {
      var LESSON = { 'Anagram': 'anagrams', 'Hidden word': 'hidden-words', 'Charade': 'charades', 'Container': 'containers',
        'Double definition': 'double-definitions', 'Homophone': 'homophones' }; // the other tricks: the signpost list
      // The page itself lists earlier clues up to its last build; add the days since then, newest on top.
      for (var k = Math.max(+past.getAttribute('data-last') + 1, num - 30); k < num; k++) {
        var o = data.clues[(k - 1) % n];
        var when = new Date(start.getFullYear(), start.getMonth(), start.getDate() + k - 1)
          .toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
        past.insertAdjacentHTML('afterbegin', '<li class="clue"><p class="small">No. ' + k + ' · ' + esc(when) + '</p><p class="ct">' +
          esc(o.parts.join('')) + ' <span class="en">' + esc(o.en) + '</span></p><details><summary>Answer and how it works</summary><p class="ans">' +
          esc(o.answer) + '</p><p class="small">Type of clue: <a href="../learn/' + (LESSON[o.type] || 'indicators') + '/">' + esc(o.type.toLowerCase()) + '</a>. Definition: “' + esc(o.parts[1].trim() || 'the two halves') +
          '”.</p><ol class="steps">' + o.steps.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ol></details></li>');
      }
    } else if (day > 0) {
      var y = data.clues[(day - 1) % n];
      host.insertAdjacentHTML('beforeend', '<details class="dq-y"><summary>Yesterday’s clue and answer</summary><p>“' +
        esc(y.parts.join('')) + ' ' + esc(y.en) + '”: <b>' + esc(y.answer) + '</b>. ' + esc(y.steps[y.steps.length - 1]) + '</p></details>');
    }

    var box = host.querySelector('.dq');
    var input = box.querySelector('input'), msg = box.querySelector('.dq-m');
    var lis = Array.prototype.slice.call(box.querySelectorAll('li'));
    var done = box.querySelector('.dq-done');

    var result = function () {
      if (s.shown) return 'answer shown';
      return s.hints === 0 ? 'solved cold' : 'solved with ' + s.hints + ' hint' + (s.hints === 1 ? '' : 's');
    };
    var streak = function () {
      var solvedDays = load('dq.solved', []);
      var k = 0;
      while (solvedDays.indexOf(num - k) !== -1) k++;
      return k;
    };
    var shareText = function () {
      return 'Cryptic Daily · Clue No. ' + num + ' · ' + result() + '\n“' + clueText + ' ' + c.en + '”\n' + SITE;
    };
    var showHints = function (k) {
      if (k > 0) box.classList.add('dq-def');
      lis.forEach(function (li, i) { li.classList.toggle('on', i < k); });
    };
    var finish = function (text) {
      box.classList.add('solved', 'dq-def');
      lis.forEach(function (li) { li.classList.add('on'); });
      box.querySelector('.dq-a').hidden = false;
      box.querySelector('.dq-s').hidden = false;
      box.querySelector('form').hidden = true;
      box.querySelector('.dq-h').hidden = true;
      msg.textContent = text;
      msg.className = 'dq-m ok';
      var sk = s.shown ? 0 : streak();
      done.hidden = false;
      done.innerHTML = '<div class="dq-r"><button type="button" class="dq-share">Share</button>' +
        '<span>' + (sk > 1 ? sk + ' days in a row. ' : '') + 'A new clue tomorrow.</span></div>';
      done.querySelector('.dq-share').addEventListener('click', function () {
        var t = shareText();
        if (navigator.share) { navigator.share({ text: t }).catch(function () {}); return; }
        if (navigator.clipboard) {
          navigator.clipboard.writeText(t).then(function () { msg.textContent = 'Copied. Paste it anywhere.'; });
        }
      });
    };

    if (s.solved || s.shown) finish(s.shown ? '' : 'You solved it (' + result() + ').');
    else showHints(s.hints);

    box.querySelector('form').addEventListener('submit', function (e) {
      e.preventDefault();
      var got = clean(input.value);
      if (!got) return;
      if (got === c.a) {
        s.solved = true;
        save(key, s);
        if (!s.shown) { var sd = load('dq.solved', []); if (sd.indexOf(num) === -1) { sd.push(num); save('dq.solved', sd.slice(-400)); } }
        finish('Yes! That’s it (' + result() + ').');
        return;
      }
      msg.className = 'dq-m';
      msg.textContent = got.length !== c.a.length
        ? 'Not quite: the answer has ' + c.a.length + ' letters.'
        : 'Not quite. Try a hint.';
    });
    box.querySelector('.dq-h').addEventListener('click', function (e) {
      var h = e.target.getAttribute && e.target.getAttribute('data-h');
      if (!h) return;
      if (h === 'all') { s.shown = true; save(key, s); finish(''); return; }
      // The last step usually spells out the answer, so hints stop one short of it.
      if (s.hints < lis.length - 1) { s.hints++; save(key, s); showHints(s.hints); }
      else { msg.className = 'dq-m'; msg.textContent = 'That’s every hint before the answer.'; }
    });
  }).catch(function () {
    host.innerHTML = '<p>Today’s clue could not load. <a href="' + SITE + '">Try again</a>.</p>';
  });
})();
