const directions = ['gallery', 'signal', 'afterglow'];
const chosen = new URLSearchParams(location.search).get('style');
if (directions.includes(chosen)) {
  document.documentElement.dataset.style = chosen;
  document.addEventListener('DOMContentLoaded', () => {
    const bar = document.createElement('aside');
    bar.className = 'direction-bar';
    bar.setAttribute('aria-label', 'Design direction preview');
    const title = document.createElement('span');
    title.textContent = `${String(directions.indexOf(chosen) + 1).padStart(2, '0')} / ${chosen.toUpperCase()} — DESIGN STUDY`;
    const compare = document.createElement('a');
    compare.href = 'styles.html'; compare.textContent = 'Compare styles ↗';
    const original = document.createElement('a');
    original.href = 'index.html'; original.textContent = 'Original';
    bar.append(title, compare, original);
    document.body.prepend(bar);
  });
}
