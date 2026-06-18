/* PoliCity — decorative scenery: drifting clouds + gentle parallax.
   Header/footer/content are real HTML in each page; this only animates ambiance. */
(function () {
  function buildClouds() {
    var sky = document.querySelector('.sky-clouds');
    if (!sky) return;
    var rows = [
      { top: 8,  scale: 1.0,  dur: 70, delay: 0 },
      { top: 18, scale: 0.7,  dur: 92, delay: -34 },
      { top: 13, scale: 1.25, dur: 58, delay: -48 },
      { top: 30, scale: 0.85, dur: 100,delay: -16 },
      { top: 24, scale: 1.05, dur: 80, delay: -62 },
      { top: 40, scale: 0.65, dur: 112,delay: -22 }
    ];
    rows.forEach(function (r) {
      var c = document.createElement('img');
      c.src = '/static/assets/cloud.png';
      c.alt = '';
      c.className = 'cloud';
      c.style.top = r.top + '%';
      c.style.width = (88 * r.scale) + 'px';
      c.style.animation = 'drift ' + r.dur + 's linear ' + r.delay + 's infinite';
      if (Math.random() > 0.5) c.style.transform = 'scaleX(-1)';
      sky.appendChild(c);
    });
  }

  function parallax() {
    var flora = document.querySelectorAll('.flora');
    var lamps = document.querySelectorAll('.lamp');
    var ticking = false;
    window.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        var y = window.scrollY * 0.06;
        flora.forEach(function (f) { f.style.transform = 'translateY(' + y + 'px)'; });
        lamps.forEach(function (l) { l.style.transform = 'translateY(' + (y * 0.7) + 'px)'; });
        ticking = false;
      });
    }, { passive: true });
  }

  function mobileNav() {
    var btn = document.querySelector('.nav-toggle');
    var nav = document.querySelector('.main-nav');
    if (btn && nav) btn.addEventListener('click', function () { nav.classList.toggle('open'); });
  }

  function navDropdown() {
    var dd = document.querySelector('.nav-dropdown');
    if (!dd) return;
    var trigger = dd.querySelector('.nav-link');
    // toggle on click (so it works on touch / and lets parent link not navigate to '#')
    trigger.addEventListener('click', function (e) {
      e.preventDefault();
      dd.classList.toggle('open');
    });
    document.addEventListener('click', function (e) {
      if (!dd.contains(e.target)) dd.classList.remove('open');
    });
  }

  function ready(fn) {
    if (document.readyState !== 'loading') fn();
    else document.addEventListener('DOMContentLoaded', fn);
  }
  ready(function () { buildClouds(); parallax(); mobileNav(); navDropdown(); });
})();