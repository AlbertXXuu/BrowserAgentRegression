const tabs = [...document.querySelectorAll('[role="tab"]')];
const panels = [...document.querySelectorAll('[role="tabpanel"]')];
const title = document.querySelector('#fixture-title');
const sourceLink = document.querySelector('#fixture-source');
const sourceRoot = sourceLink.href.slice(0, sourceLink.href.lastIndexOf('/') + 1);
const language = document.querySelector('#fixture-language');
const evidenceLink = document.querySelector('#fixture-evidence');
const localizedText = [...document.querySelectorAll('[data-zh]')].map(element => [element, element.textContent]);
const localizedAttributes = [['aria-label', 'data-zh-label'], ['placeholder', 'data-zh-placeholder']].flatMap(([attribute, translated]) =>
  [...document.querySelectorAll(`[${translated}]`)].map(element =>
    [element, attribute, element.getAttribute(attribute), element.getAttribute(translated)]));
let chinese = false;
const copy = (english, simplifiedChinese) => chinese ? simplifiedChinese : english;

function initialLanguage() {
  const explicit = new URLSearchParams(location.search).get('lang');
  if (explicit === 'zh' || explicit === 'zh-CN') return 'zh-CN';
  if (explicit === 'en') return 'en';
  const saved = document.cookie.split(';').some(cookie => cookie.trim() === 'alvenx-locale=zh-CN');
  return saved ? 'zh-CN' : 'en';
}

function showTask(id) {
  const panel = panels.find(item => item.id === id) ?? panels[0];
  for (const item of panels) item.hidden = item !== panel;
  for (const tab of tabs) {
    const selected = tab.getAttribute('aria-controls') === panel.id;
    tab.setAttribute('aria-selected', String(selected));
    tab.tabIndex = selected ? 0 : -1;
  }
  title.textContent = copy(panel.dataset.title, panel.dataset.titleZh);
  sourceLink.href = `${sourceRoot}${panel.dataset.source}.html`;
}

for (const tab of tabs) {
  tab.addEventListener('click', () => {
    const task = tab.getAttribute('aria-controls');
    history.replaceState(history.state, '', `#${task}`);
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

function updateCheckpoints(panel, checks) {
  for (const row of panel.querySelectorAll('[data-checkpoint]')) {
    const complete = checks[row.dataset.checkpoint];
    row.dataset.complete = String(complete);
    row.querySelector('strong').textContent = complete ? copy('Complete', '已完成') : copy('Waiting', '待完成');
  }
  const complete = Object.values(checks).filter(Boolean).length;
  panel.querySelector('.fixture-count').textContent = copy(`${complete} of 3 complete`, `已完成 ${complete} / 3 项`);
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
  return refresh;
}

const refreshNotifications = observeForm('notifications', (panel, status) => ({
  'preferences.product_updates.disabled': !panel.querySelector('#product-updates').checked,
  'preferences.security_alerts.enabled': panel.querySelector('#security-alerts').checked,
  'preferences.saved': !status.hidden,
}));

const email = document.querySelector('#email');
const emailError = document.querySelector('#checkout-email-error');
const refreshCheckout = observeForm('checkout', (panel, status) => ({
  'checkout.email.accepted': email.value === 'agent@example.test',
  'checkout.shipping.selected': panel.querySelector('#shipping').value === 'express',
  'checkout.confirmed': !status.hidden,
}));

function renderEmailError() {
  emailError.textContent = email.validity.valueMissing
    ? copy('Enter an email address.', '请输入邮箱地址。')
    : copy('Enter a valid email address.', '请输入有效的邮箱地址。');
}

email.addEventListener('invalid', event => {
  event.preventDefault();
  renderEmailError();
  emailError.hidden = false;
  email.setAttribute('aria-invalid', 'true');
  email.setAttribute('aria-describedby', emailError.id);
  email.focus();
});

function clearEmailError() {
  emailError.hidden = true;
  email.removeAttribute('aria-invalid');
  email.removeAttribute('aria-describedby');
}

email.addEventListener('input', clearEmailError);
email.form.addEventListener('reset', clearEmailError);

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
let submittedQuery = '';
let selectedProduct;

function renderProduct() {
  const name = selectedProduct.closest('article').querySelector('h2').textContent;
  details.querySelector('#detail-name').textContent = name;
  details.querySelector('#detail-description').textContent = copy(selectedProduct.dataset.description, selectedProduct.dataset.descriptionZh);
  save.setAttribute('aria-label', copy(`Save ${name}`, `收藏${name}`));
  if (!saved.hidden) saved.textContent = copy(`${name} saved to shortlist`, `已将${name}加入收藏`);
}

function refreshCatalog() {
  const matches = cards.filter(card => !card.hidden).length;
  if (results.hidden) resultStatus.textContent = '';
  else if (!submittedQuery) resultStatus.textContent = copy('Enter a product name to search.', '请输入商品名称进行搜索。');
  else if (matches === 0) resultStatus.textContent = copy('No products found. Try another search.', '未找到商品。请换一个关键词。');
  else resultStatus.textContent = copy(`${matches} product${matches === 1 ? '' : 's'} found`, `找到 ${matches} 件商品`);
  if (!details.hidden) renderProduct();
  updateCheckpoints(catalog, {
    'catalog.query.applied': !results.hidden && !targetCard.hidden && matches === 1,
    'catalog.product.opened': !details.hidden && details.dataset.product === targetProduct,
    'catalog.product.saved': !saved.hidden && details.dataset.product === targetProduct,
  });
}

function clearProduct() {
  details.hidden = true;
  saved.hidden = true;
}

searchForm.addEventListener('submit', event => {
  event.preventDefault();
  submittedQuery = catalog.querySelector('#query').value.trim().toLowerCase();
  for (const card of cards) {
    card.hidden = !submittedQuery || !card.dataset.search.includes(submittedQuery);
  }
  clearProduct();
  results.hidden = false;
  refreshCatalog();
});

for (const button of results.querySelectorAll('[data-product]')) {
  button.addEventListener('click', () => {
    selectedProduct = button;
    details.dataset.product = button.dataset.product;
    saved.hidden = true;
    details.hidden = false;
    refreshCatalog();
  });
}

save.addEventListener('click', () => {
  saved.hidden = false;
  refreshCatalog();
});

searchForm.addEventListener('reset', () => {
  clearProduct();
  results.hidden = true;
  refreshCatalog();
});

function renderLanguage(locale) {
  chinese = locale === 'zh-CN';
  document.documentElement.lang = locale;
  language.value = locale;
  const explicit = new URLSearchParams(location.search).get('lang');
  evidenceLink.setAttribute('href', copy(explicit === 'en' ? '../?lang=en' : '../', '../?lang=zh-CN'));
  document.title = copy('Browser Agent Regression Tasks | AlvenX', '浏览器代理回归任务 | AlvenX');
  const description = copy('Try three sample browser tasks and see their checkpoints update as you work.', '体验三个浏览器示例任务，查看检查点的即时结果。');
  document.querySelector('meta[name="description"]').content = description;
  document.querySelector('meta[property="og:title"]').content = document.title;
  document.querySelector('meta[property="og:description"]').content = description;
  document.querySelector('meta[property="og:locale"]').content = copy('en_US', 'zh_CN');
  for (const [element, english] of localizedText) element.textContent = copy(english, element.dataset.zh);
  for (const [element, attribute, english, translated] of localizedAttributes) {
    element.setAttribute(attribute, copy(english, translated));
  }
  showTask(location.hash.slice(1));
  refreshNotifications();
  refreshCheckout();
  refreshCatalog();
  if (!emailError.hidden) renderEmailError();
}

language.addEventListener('change', () => {
  const maxAge = language.value === 'zh-CN' ? 31536000 : 0;
  const secure = location.protocol === 'https:' ? '; Secure' : '';
  document.cookie = `alvenx-locale=${language.value}; Path=/; Max-Age=${maxAge}; SameSite=Lax${secure}`;
  const url = new URL(location.href);
  if (url.searchParams.has('lang')) {
    url.searchParams.delete('lang');
    history.replaceState(history.state, '', url);
  }
  renderLanguage(language.value);
});

window.addEventListener('pageshow', event => { if (event.persisted) renderLanguage(initialLanguage()); });
renderLanguage(initialLanguage());
document.querySelector('#fixture-controls').hidden = false;
