const menuToggle = document.querySelector('.menu-toggle');
if (menuToggle) menuToggle.addEventListener('click', () => {
  const menu = document.querySelector('#main-menu');
  const open = menu.classList.toggle('open');
  menuToggle.setAttribute('aria-expanded', String(open));
});

window.renderGroupsChart = (groups) => {
  const canvas = document.querySelector('#groups-chart');
  if (!canvas || !window.Chart) return;
  new window.Chart(canvas, {
    type: 'bar',
    data: { labels: groups.map((item) => item.group), datasets: [{ label: 'Saldo em aberto', data: groups.map((item) => Number(item.amount)), backgroundColor: '#9c7550' }] },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });
};

document.querySelectorAll('[data-close-modal]').forEach((button) => {
  button.addEventListener('click', () => button.closest('dialog')?.close());
});
