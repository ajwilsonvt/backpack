// Applies the saved theme before the page paints, then wires the toggle.
(() => {
  const themes = ['system', 'light', 'dark'];
  const root = document.documentElement;
  const apply = (theme) => {
    root.dataset.theme = theme;
    const button = document.querySelector('[data-theme-toggle]');
    if (button) {
      button.textContent = `Theme: ${theme}`;
      button.hidden = false;
    }
  };
  apply(localStorage.getItem('theme') || 'system');
  document.addEventListener('DOMContentLoaded', () => {
    apply(root.dataset.theme);
    document.querySelector('[data-theme-toggle]').addEventListener('click', () => {
      const next = themes[(themes.indexOf(root.dataset.theme) + 1) % themes.length];
      localStorage.setItem('theme', next);
      apply(next);
    });
  });
})();
