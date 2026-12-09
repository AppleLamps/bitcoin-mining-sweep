const filter = document.querySelector('#filter');
const rows = Array.from(document.querySelectorAll('#rows tr'));
const count = document.querySelector('#shown');
const group = document.querySelector('#group');
if (filter && count) {
  function show() {
    const query = filter.value.trim().toLowerCase().replaceAll(',', '');
    let n = 0;
    for (const row of rows) {
      row.hidden = !row.dataset.search.includes(query) || Boolean(group.value && row.dataset.group !== group.value);
      if (!row.hidden) n++;
    }
    count.textContent = `${n} of ${rows.length} records`;
  }
  filter.addEventListener('input', show);
  group.addEventListener('change', show);
  group.hidden = false;
  filter.hidden = false;
  document.querySelector('#filter-label').hidden = false;
  show();
}
