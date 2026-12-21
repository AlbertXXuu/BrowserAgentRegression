const home = document.querySelector('[data-alvenx-home]');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
home.addEventListener('click', () => {
  if (window.scrollY === 0) return;
  window.scrollTo({ top: 0, left: window.scrollX, behavior: reducedMotion.matches ? 'instant' : 'smooth' });
});

const tabs = [...document.querySelectorAll('[role="tab"]')];
const panels = [...document.querySelectorAll('[role="tabpanel"]')];
const title = document.querySelector('#fixture-title');
const sourceLink = document.querySelector('#fixture-source');
const sourceRoot = sourceLink.href.slice(0, sourceLink.href.lastIndexOf('/') + 1);

function showTask(id) {
  const panel = panels.find(item => item.id === id) ?? panels[0];
  for (const item of panels) item.hidden = item !== panel;
  for (const tab of tabs) {
    const selected = tab.getAttribute('aria-controls') === panel.id;
    tab.setAttribute('aria-selected', String(selected));
    tab.tabIndex = selected ? 0 : -1;
  }
  title.textContent = panel.dataset.title;
  sourceLink.href = `${sourceRoot}${panel.dataset.source}.html`;
}

for (const tab of tabs) {
  tab.addEventListener('click', () => {
    const task = tab.getAttribute('aria-controls');
    history.replaceState(null, '', `#${task}`);
    showTask(task);
  });
  tab.addEventListener('keydown', event => {
    const index = tabs.indexOf(tab);
    const next = {
      ArrowLeft: (index + tabs.length - 1) % tabs.length,
      ArrowRight: (index + 1) % tabs.length,
      Home: 0,
      End: tabs.length - 1,
    }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    tabs[next].click();
    tabs[next].focus();
  });
}
window.addEventListener('hashchange', () => showTask(location.hash.slice(1)));
showTask(location.hash.slice(1));

function updateCheckpoints(panel, checks) {
  for (const row of panel.querySelectorAll('[data-checkpoint]')) {
    const complete = checks[row.dataset.checkpoint];
    row.dataset.complete = String(complete);
    row.querySelector('strong').textContent = complete ? 'Complete' : 'Waiting';
  }
  panel.querySelector('.fixture-count').textContent = `${Object.values(checks).filter(Boolean).length} of 3 complete`;
}

function observeForm(id, readChecks) {
  const panel = document.getElementById(id);
  const form = panel.querySelector('form');
  const status = panel.querySelector('[role="status"]');
  const refresh = () => updateCheckpoints(panel, readChecks(panel, status));
  form.addEventListener('submit', event => {
    event.preventDefault();
    status.hidden = false;
    refresh();
  });
  form.addEventListener('input', () => {
    status.hidden = true;
    refresh();
  });
  form.addEventListener('reset', () => {
    status.hidden = true;
    requestAnimationFrame(refresh);
  });
  refresh();
}

observeForm('notifications', (panel, status) => ({
  'preferences.product_updates.disabled': !panel.querySelector('#product-updates').checked,
  'preferences.security_alerts.enabled': panel.querySelector('#security-alerts').checked,
  'preferences.saved': !status.hidden && status.textContent === 'Preferences saved',
}));

observeForm('checkout', (panel, status) => ({
  'checkout.email.accepted': panel.querySelector('#email').value === 'agent@example.test',
  'checkout.shipping.selected': panel.querySelector('#shipping').value === 'express',
  'checkout.confirmed': !status.hidden && status.textContent === 'Order confirmed',
}));

const catalog = document.querySelector('#catalog');
const searchForm = catalog.querySelector('form');
const results = catalog.querySelector('#results');
const cards = [...results.querySelectorAll('article')];
const details = catalog.querySelector('#product-details');
const save = details.querySelector('#save-product');
const saved = details.querySelector('#saved-status');
const resultStatus = catalog.querySelector('#result-status');
const targetProduct = 'Northstar Trail Camera';
const targetCard = cards.find(card => card.querySelector('h2').textContent === targetProduct);

function refreshCatalog() {
  updateCheckpoints(catalog, {
    'catalog.query.applied': !results.hidden && !targetCard.hidden && resultStatus.textContent === '1 product found',
    'catalog.product.opened': !details.hidden && details.dataset.product === targetProduct,
    'catalog.product.saved': !saved.hidden && saved.textContent === `${targetProduct} saved to shortlist`,
  });
}

function clearProduct() {
  details.hidden = true;
  saved.hidden = true;
}

searchForm.addEventListener('submit', event => {
  event.preventDefault();
  const query = catalog.querySelector('#query').value.trim().toLowerCase();
  let matches = 0;
  for (const card of cards) {
    const matched = query.length > 0 && card.dataset.search.includes(query);
    card.hidden = !matched;
    matches += Number(matched);
  }
  clearProduct();
  results.hidden = false;
  resultStatus.textContent = `${matches} product${matches === 1 ? '' : 's'} found`;
  refreshCatalog();
});

for (const button of results.querySelectorAll('[data-product]')) {
  button.addEventListener('click', () => {
    const {product, description} = button.dataset;
    details.dataset.product = product;
    details.querySelector('#detail-name').textContent = product;
    details.querySelector('#detail-description').textContent = description;
    save.setAttribute('aria-label', `Save ${product}`);
    saved.hidden = true;
    details.hidden = false;
    refreshCatalog();
  });
}

save.addEventListener('click', () => {
  saved.textContent = `${details.dataset.product} saved to shortlist`;
  saved.hidden = false;
  refreshCatalog();
});

searchForm.addEventListener('reset', () => {
  clearProduct();
  results.hidden = true;
  resultStatus.textContent = '';
  refreshCatalog();
});

refreshCatalog();
