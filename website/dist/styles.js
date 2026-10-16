const directions = ['gallery', 'signal', 'afterglow'];
const requested = new URLSearchParams(location.search).get('style');
const chosen = requested === 'original' ? null : (directions.includes(requested) ? requested : 'afterglow');
if (chosen) document.documentElement.dataset.style = chosen;
else delete document.documentElement.dataset.style;
if (directions.includes(requested) || requested === 'original') {
  document.addEventListener('DOMContentLoaded', () => {
    const bar = document.createElement('aside');
    bar.className = 'direction-bar';
    bar.setAttribute('aria-label', 'Design direction preview');
    const title = document.createElement('span');
    title.textContent = `${(chosen || 'original').toUpperCase()} — DESIGN STUDY`;
    const compare = document.createElement('a');
    compare.href = 'styles.html'; compare.textContent = 'Compare styles ↗';
    const original = document.createElement('a');
    original.href = 'index.html'; original.textContent = 'FireFLY home';
    bar.append(title, compare, original);
    document.body.prepend(bar);
  });
}
