// Practice clues: check an answer, or take one hint at a time. Nothing leaves the page.
(function () {
  'use strict';
  var clean = function (s) { return (s || '').toUpperCase().replace(/[^A-Z]/g, ''); };
  Array.prototype.forEach.call(document.querySelectorAll('.clue.try'), function (fig) {
    var answer = fig.getAttribute('data-a');
    var input = fig.querySelector('input'), msg = fig.querySelector('.msg');
    var steps = Array.prototype.slice.call(fig.querySelectorAll('.steps li'));
    var ans = fig.querySelector('.ans');
    var shown = 0;
    var finish = function (text) {
      fig.classList.add('solved', 'show-def');
      steps.forEach(function (li) { li.classList.add('on'); });
      ans.hidden = false;
      msg.textContent = text;
      msg.className = 'msg ok';
    };
    fig.querySelector('form').addEventListener('submit', function (e) {
      e.preventDefault();
      var got = clean(input.value);
      if (!got) return;
      if (got === answer) { finish('Yes! That’s it.'); return; }
      msg.className = 'msg';
      msg.textContent = got.length !== answer.length
        ? 'Not quite: the answer has ' + answer.length + ' letters.'
        : 'Not quite. Try a hint.';
    });
    fig.querySelector('.hints').addEventListener('click', function (e) {
      var h = e.target.getAttribute && e.target.getAttribute('data-h');
      if (!h) return;
      if (h === 'def') { fig.classList.add('show-def'); return; }
      if (h === 'all') { finish(''); return; }
      fig.classList.add('show-def');
      // The last step usually spells out the answer, so stop one short of it.
      if (shown < steps.length - 1) { steps[shown].classList.add('on'); shown++; }
      else { msg.className = 'msg'; msg.textContent = 'That’s every hint before the answer.'; }
    });
  });
  // Spot the definition: pick an end, then see the answer and the full explanation.
  var picks = document.querySelectorAll('.clue.pick'), score = document.getElementById('score');
  var tried = 0, right = 0;
  Array.prototype.forEach.call(picks, function (fig) {
    var where = fig.getAttribute('data-d');
    fig.querySelector('.opts').addEventListener('click', function (e) {
      var p = e.target.getAttribute && e.target.getAttribute('data-p');
      if (!p || fig.classList.contains('done')) return;
      var ok = p === where, msg = fig.querySelector('.msg');
      fig.classList.add('done', 'show-def');
      if (ok) { fig.classList.add('solved'); right++; }
      tried++;
      msg.className = ok ? 'msg ok' : 'msg';
      msg.textContent = (ok ? 'Yes: ' : 'Not this one: ') + 'the definition is at the ' + where + '.';
      fig.querySelector('.reveal').hidden = false;
      if (score) score.textContent = ' Score: ' + right + ' of ' + tried + (tried === picks.length ? '. Done!' : '.');
    });
  });
  // Name the trick: pick the trick the marked signpost names.
  var sorts = document.querySelectorAll('.clue.sort'), sortScore = document.getElementById('sort-score');
  var sTried = 0, sRight = 0;
  Array.prototype.forEach.call(sorts, function (fig) {
    var key = fig.getAttribute('data-k');
    var label = function (k) { var b = fig.querySelector('[data-k="' + k + '"]'); return b ? b.textContent.toLowerCase() : k; };
    fig.querySelector('.opts').addEventListener('click', function (e) {
      var k = e.target.getAttribute && e.target.getAttribute('data-k');
      if (!k || fig.classList.contains('done')) return;
      var ok = k === key, msg = fig.querySelector('.msg');
      fig.classList.add('done');
      if (ok) { fig.classList.add('solved'); sRight++; }
      sTried++;
      msg.className = ok ? 'msg ok' : 'msg';
      msg.textContent = (ok ? 'Yes: ' : 'Not this one: ') + 'it is a ' + label(key) + ' signpost.';
      fig.querySelector('.reveal').hidden = false;
      if (sortScore) sortScore.textContent = ' Score: ' + sRight + ' of ' + sTried + (sTried === sorts.length ? '. Done!' : '.');
    });
  });
  // Shuffle the fodder letters into tiles.
  var sh = document.getElementById('sh'), shGo = document.getElementById('sh-go'), shOut = document.getElementById('sh-out');
  if (sh && shGo && shOut) {
    var shuffle = function () {
      var a = clean(sh.value).split('');
      for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; }
      shOut.textContent = '';
      a.forEach(function (ch) { var s = document.createElement('span'); s.textContent = ch; shOut.appendChild(s); });
    };
    shGo.addEventListener('click', shuffle);
    sh.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); shuffle(); } });
  }
  var q = document.getElementById('q');
  if (q) {
    var rows = Array.prototype.slice.call(document.querySelectorAll('#abbr tbody tr'));
    q.addEventListener('input', function () {
      var v = q.value.trim().toLowerCase();
      rows.forEach(function (r) { r.hidden = v && r.textContent.toLowerCase().indexOf(v) === -1; });
    });
  }
})();
