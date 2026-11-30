/* Service tariff context. Loaded only on the service page; delivery remains in lead.js. */
(() => {
  'use strict';
  const dialog = document.querySelector('[data-quote-dialog]');
  if (!dialog) return;
  const form = dialog.querySelector('form[data-lead]');
  const heading = document.getElementById(dialog.getAttribute('aria-labelledby'));
  const description = dialog.querySelector(':scope > p');
  const submit = form.querySelector('[type="submit"]');
  const success = document.getElementById(form.dataset.ok);
  const successText = success.querySelector('p');
  const message = form.elements.message;
  const messageLabel = form.querySelector(`label[for="${message.id}"]`);
  const defaults = {
    title: heading.textContent, description: description.textContent,
    submit: submit.textContent, success: successText.textContent,
    label: messageLabel.textContent, placeholder: message.placeholder
  };
  const plans = {basic: 'Базовый', standard: 'Стандарт', premium: 'Премиум'};
  const category = document.createElement('input');
  category.type = 'hidden'; category.name = 'category'; category.value = '';
  form.append(category);
  const summary = document.createElement('p');
  summary.dataset.servicePlanSummary = ''; summary.hidden = true;
  summary.setAttribute('aria-live', 'polite');
  dialog.insertBefore(summary, form);

  function resetSuccess() {
    if (success.hidden) return;
    form.reset(); form.style.removeProperty('display');
    delete form.dataset.pending;
    success.hidden = true; success.style.removeProperty('display');
    submit.disabled = false;
    for (const field of form.elements) field.setCustomValidity?.('');
  }
  function show() {
    if (dialog.open) return;
    document.querySelector('dialog[open]')?.close();
    dialog.showModal();
  }
  function busy(event) {
    if (!form.dataset.pending || !success.hidden) return false;
    event.preventDefault(); event.stopImmediatePropagation(); show();
    return true;
  }
  function setContext(plan) {
    resetSuccess();
    heading.textContent = 'Заявка на сервисное обслуживание';
    description.textContent = plan === 'premium'
      ? 'Расскажите об оборудовании и требованиях к поддержке — обсудим условия обслуживания по тарифу «Премиум».'
      : 'Расскажите об оборудовании и задаче — обсудим подключение сервисного обслуживания.';
    summary.textContent = `Выбранный тариф: ${plans[plan]}`; summary.hidden = false;
    category.value = `Сервисное обслуживание — тариф «${plans[plan]}»`;
    messageLabel.textContent = 'Оборудование и задача по обслуживанию';
    message.placeholder = 'Укажите оборудование, количество устройств и что требуется по обслуживанию';
    submit.textContent = 'Отправить заявку на обслуживание';
    submit.dataset.originalLabel = submit.textContent;
    successText.textContent = 'Мы свяжемся с вами по вопросу сервисного обслуживания в течение рабочего дня.';
    const error = form.querySelector('.form-err'); if (error) error.hidden = true;
  }
  function restoreGeneric() {
    heading.textContent = defaults.title; description.textContent = defaults.description;
    summary.hidden = true; category.value = '';
    messageLabel.textContent = defaults.label; message.placeholder = defaults.placeholder;
    submit.textContent = defaults.submit; submit.dataset.originalLabel = defaults.submit;
    successText.textContent = defaults.success;
  }
  form.addEventListener('input', () => {
    if (summary.hidden || form.dataset.pending) return;
    const error = form.querySelector('.form-err'); if (error) error.hidden = true;
  });
  document.addEventListener('click', event => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const tariff = event.target.closest('[data-service-plan]');
    if (tariff && Object.hasOwn(plans, tariff.dataset.servicePlan)) {
      if (busy(event)) return;
      event.preventDefault(); event.stopImmediatePropagation();
      setContext(tariff.dataset.servicePlan); show(); return;
    }
    const trigger = event.target.closest('[data-dialog="project"], a[href]');
    if (!trigger || trigger.target === '_blank') return;
    const url = trigger.href && new URL(trigger.href, location.href);
    const legacy = url?.origin === location.origin &&
      (url.pathname === '/' || url.pathname.endsWith('/pelcom-landing.html')) && url.hash === '#contact';
    if (!legacy && trigger.dataset.dialog !== 'project') return;
    if (busy(event)) return;
    // Let the shared dialog handler perform its usual success reset/open logic.
    restoreGeneric();
  }, true);
})();
