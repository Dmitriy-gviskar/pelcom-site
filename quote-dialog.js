(() => {
  'use strict';
  const dialog = document.querySelector('[data-quote-dialog]');
  if (!dialog) return;
  const form = dialog.querySelector('form[data-lead]');
  const submit = form.querySelector('[type="submit"]');
  const success = document.getElementById(form.dataset.ok);
  const heading = document.getElementById(dialog.getAttribute('aria-labelledby'));
  const description = dialog.querySelector(':scope > p');
  const message = form.elements.message;
  const messageLabel = form.querySelector(`label[for="${message.id}"]`);
  const successText = success.querySelector('p');
  const category = form.elements.category || form.appendChild(Object.assign(document.createElement('input'), {type: 'hidden', name: 'category'}));
  const generic = {title: 'Связаться с Pelcom', description: 'Расскажите, по какому вопросу хотите связаться. Ответим в течение рабочего дня.', label: 'Сообщение', placeholder: 'Опишите ваш вопрос', category: '', submit: 'Отправить заявку', success: 'Мы свяжемся с вами в течение рабочего дня.'};
  function context(trigger) {
    const kind = trigger?.dataset.quoteKind;
    if (kind === 'service-contract') return {title: 'Подготовить договор на обслуживание', description: 'Укажите оборудование и задачу по обслуживанию — свяжемся с вами для подготовки договора.', label: 'Оборудование и условия обслуживания', placeholder: 'Укажите оборудование, количество устройств и адрес обслуживания', category: 'Подготовка договора на сервисное обслуживание', submit: 'Запросить подготовку договора', success: 'Мы свяжемся с вами для подготовки договора на обслуживание.'};
    if (kind === 'engineering' || trigger?.closest('#engineering')) return {title: 'Обсудить разработку оборудования', description: 'Расскажите об идее и требованиях — обсудим проектирование и разработку решения.', label: 'Задача на разработку', placeholder: 'Опишите назначение оборудования и основные требования', category: 'Инжиниринг — разработка оборудования', submit: 'Обсудить разработку', success: 'Мы свяжемся с вами по задаче на разработку.'};
    if (!trigger || trigger.closest('header, footer, .fab, .pelcom-contact') || /Связаться/i.test(trigger.textContent)) return generic;
    const path = location.pathname;
    const h1 = document.querySelector('h1')?.innerText.replace(/\s+/g, ' ').trim() || '';
    if (path.startsWith('/catalog/') && path !== '/catalog/') {
      const name = h1.split(/\s+[—–]\s+/)[0];
      return {title: path.split('/').filter(Boolean).length >= 3 ? `Запросить КП на ${name}` : `Запросить КП: ${name}`, description: 'Укажите задачу и необходимое количество — подготовим предложение по выбранному оборудованию.', label: 'Задача и комплектация', placeholder: 'Укажите количество, место установки и требования к комплектации', category: `КП на оборудование — ${name}`, submit: 'Запросить КП', success: 'Мы свяжемся с вами по запросу выбранного оборудования.'};
    }
    if (path.startsWith('/solutions/')) {
      const name = path === '/solutions/' ? 'отраслевого проекта' : h1;
      return {title: `Обсудить решение: ${name}`, description: 'Расскажите об объекте и задаче — обсудим состав отраслевого решения.', label: 'Объект и задача', placeholder: 'Опишите объект, аудиторию и задачу проекта', category: `Отраслевое решение — ${name}`, submit: 'Обсудить решение', success: 'Мы свяжемся с вами по отраслевому проекту.'};
    }
    if (path.startsWith('/software/')) {
      const name = trigger.querySelector('.branded-name')?.textContent.trim() || (path !== '/software/' ? h1 : 'программного обеспечения');
      return {title: `Запросить демонстрацию ${name}`, description: 'Расскажите, для какой задачи выбираете программу — обсудим демонстрацию и варианты применения.', label: 'Задача для программы', placeholder: 'Опишите сценарий использования и оборудование', category: `Демонстрация ПО — ${name}`, submit: 'Запросить демонстрацию', success: 'Мы свяжемся с вами по вопросу демонстрации программы.'};
    }
    return generic;
  }
  function open(config) {
    if (form.dataset.pending && success.hidden) { if (!dialog.open) dialog.showModal(); return; }
    if (!success.hidden) {
      form.reset(); form.style.removeProperty('display'); delete form.dataset.pending;
      success.style.removeProperty('display'); success.hidden = true; submit.disabled = false;
      for (const field of form.elements) field.setCustomValidity?.('');
    }
    heading.textContent = config.title; description.textContent = config.description;
    messageLabel.textContent = config.label; message.placeholder = config.placeholder;
    category.value = config.category;
    submit.textContent = config.submit; submit.dataset.originalLabel = config.submit;
    successText.textContent = config.success;
    const error = form.querySelector('.form-err'); if (error) error.hidden = true;
    if (dialog.open) return;
    document.querySelector('dialog[open]')?.close(); dialog.showModal();
  }
  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const trigger = event.target.closest('[data-dialog="project"], a[href], button[onclick]');
    if (!trigger || trigger.target === '_blank') return;
    const url = trigger.href && new URL(trigger.href, location.href);
    const legacyLink = url?.origin === location.origin && (url.pathname === '/' || url.pathname.endsWith('/pelcom-landing.html')) && url.hash === '#contact';
    const legacyButton = /location\.href\s*=\s*['"](?:\/|(?:\/)?pelcom-landing\.html)#contact['"]/.test(trigger.getAttribute('onclick') || '');
    if (!legacyLink && !legacyButton && trigger.dataset.dialog !== 'project') return;
    event.preventDefault(); event.stopImmediatePropagation();
    const header = trigger.closest('header');
    if (header) {header.querySelector('nav')?.classList.remove('open');header.querySelector('[aria-label="Меню"]')?.setAttribute('aria-expanded', 'false');}
    open(context(trigger));
  }, true);
  form.addEventListener('input', () => {if (!form.dataset.pending) {const error = form.querySelector('.form-err'); if (error) error.hidden = true;}});
  function openFromHash() {if (location.hash === '#contact') open(generic);}
  window.addEventListener('hashchange', openFromHash); openFromHash();
  dialog.querySelector('.dialog-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {if (location.hash === '#contact') history.replaceState(history.state, '', location.pathname + location.search);});
  dialog.addEventListener('click', event => {if (event.target !== dialog) return; const r = dialog.getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();});
})();
