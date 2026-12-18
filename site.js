(function () {
  const menu = document.querySelector('.site-menu');
  if (menu) {
    document.addEventListener('click', function (event) {
      if (menu.open && !menu.contains(event.target)) menu.open = false;
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && menu.open) {
        menu.open = false;
        menu.querySelector('summary').focus();
      }
    });
  }
  document.querySelectorAll('.gallery button[data-src]').forEach(function (button) {
    button.addEventListener('click', function () {
      const gallery = button.closest('.gallery');
      const image = gallery.parentElement.querySelector('.stage img');
      if (!image) return;
      image.src = button.dataset.src;
      image.alt = button.dataset.alt || '';
      gallery.querySelectorAll('button').forEach(function (item) {
        item.setAttribute('aria-pressed', String(item === button));
      });
    });
  });
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  document.querySelectorAll('.native-hero__video').forEach(function (video) {
    const control = document.createElement('button');
    control.type = 'button';
    control.className = 'site-media-control';
    function update() { control.textContent = video.paused ? 'Play background video' : 'Pause background video'; }
    if (motion.matches) video.pause();
    video.addEventListener('play', update);
    video.addEventListener('pause', update);
    control.addEventListener('click', function () {
      if (video.paused) video.play().catch(update);
      else video.pause();
    });
    video.closest('.native-hero').insertAdjacentElement('afterend', control);
    update();
  });
  document.querySelectorAll('.press-slider__marquee-track').forEach(function (track) {
    const control = document.createElement('button');
    control.type = 'button';
    control.className = 'site-media-control';
    let paused = motion.matches;
    function update() {
      track.style.animationPlayState = paused ? 'paused' : 'running';
      control.textContent = paused ? 'Play logo animation' : 'Pause logo animation';
    }
    control.addEventListener('click', function () { paused = !paused; update(); });
    track.parentElement.insertAdjacentElement('afterend', control);
    update();
  });
})();
