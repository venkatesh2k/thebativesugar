(function () {
  const menu = document.querySelector('.native-mobile-menu');
  if (!menu) return;
  const summary = menu.querySelector('summary');
  document.addEventListener('click', function (event) {
    if (menu.open && !menu.contains(event.target)) menu.open = false;
  });
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && menu.open) {
      menu.open = false;
      summary.focus();
    }
  });
  window.matchMedia('(min-width: 990px)').addEventListener('change', function (event) {
    if (event.matches) menu.open = false;
  });
})();
