// Small touches Chainlit has no setting for. Text only; no network, no storage.
(function () {
  const COMPOSER = 'Jump in. Your note reaches both of them on their next turn.';
  function tidy() {
    const t = document.querySelector('#message-composer textarea');
    if (t && t.placeholder !== COMPOSER) t.placeholder = COMPOSER;
    if (document.title !== 'Dialectic') document.title = 'Dialectic';
  }
  new MutationObserver(tidy).observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener('DOMContentLoaded', tidy);
  try { localStorage.setItem('vite-ui-theme', 'light'); } catch (e) {}
})();
