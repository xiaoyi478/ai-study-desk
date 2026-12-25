(function () {
  'use strict';

  var root = document.documentElement;
  try {
    var saved = localStorage.getItem('study.theme');
    if (saved === 'light' || saved === 'dark') root.dataset.theme = saved;
  } catch (e) {}

  var btn = document.getElementById('theme-toggle');
  if (btn) {
    btn.addEventListener('click', function () {
      var explicit = root.dataset.theme;
      var cur = explicit || (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
      var next = cur === 'dark' ? 'light' : 'dark';
      root.dataset.theme = next;
      try {
        localStorage.setItem('study.theme', next);
      } catch (e) {}
    });
  }

  var bar = document.getElementById('reading-progress-bar');
  function onScroll() {
    if (!bar) return;
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    var pct = max > 0 ? (h.scrollTop / max) * 100 : 0;
    bar.style.width = Math.max(0, Math.min(100, pct)) + '%';
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  onScroll();

  var links = Array.prototype.slice.call(document.querySelectorAll('.r-toc a'));
  var heads = links
    .map(function (a) {
      var id = (a.getAttribute('href') || '').replace(/^#/, '');
      return id ? document.getElementById(id) : null;
    })
    .filter(Boolean);

  if (heads.length && 'IntersectionObserver' in window) {
    var map = {};
    links.forEach(function (a) {
      map[(a.getAttribute('href') || '').replace(/^#/, '')] = a;
    });
    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          links.forEach(function (a) {
            a.classList.remove('active');
          });
          var active = map[entry.target.id];
          if (active) active.classList.add('active');
        });
      },
      { rootMargin: '-90px 0px -68% 0px', threshold: 0 }
    );
    heads.forEach(function (h) {
      io.observe(h);
    });
  }
})();
