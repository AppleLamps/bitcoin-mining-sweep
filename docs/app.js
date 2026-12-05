const filter = document.querySelector('#filter');
const rows = Array.from(document.querySelectorAll('#rows tr'));
const count = document.querySelector('#shown');
if (filter && count) {
  function show() {
    const query = filter.value.trim().toLowerCase().replaceAll(',', '');
    let n = 0;
    for (const row of rows) {
      row.hidden = !row.dataset.search.includes(query);
      if (!row.hidden) n++;
    }
    count.textContent = `${n} of ${rows.length} rewards`;
  }
  filter.addEventListener('input', show);
  filter.hidden = false;
  document.querySelector('#filter-label').hidden = false;
  show();
}
