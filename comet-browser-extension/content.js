// Read-only, on-demand page extractor. It never executes page-provided code.

const MAX_TEXT_LENGTH = 2 * 1024 * 1024;
const MAX_HTML_LENGTH = 10 * 1024 * 1024;
const SECRET_PATTERNS = [
  /\bAKIA[0-9A-Z]{16}\b/g,
  /\bgh[pousr]_[A-Za-z0-9_]{20,}\b/g,
  /\bsk-[A-Za-z0-9_-]{20,}\b/g,
  /\bBearer\s+[A-Za-z0-9._~+/=-]{20,}\b/gi,
  /\b(?:password|passwd|secret|token|api[_-]?key)\s*[:=]\s*["']?[^"' \r\n]{8,}/gi
];

function redact(value) {
  let result = String(value ?? '');
  for (const pattern of SECRET_PATTERNS) result = result.replace(pattern, '[REDACTED]');
  return result.normalize('NFKC')
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F\u200B-\u200D\uFEFF]/g, '');
}

function sanitizeHtml(value) {
  const template = document.createElement('template');
  template.innerHTML = String(value ?? '').slice(0, MAX_HTML_LENGTH);
  template.content.querySelectorAll(
    'script,style,iframe,object,embed,form,base,meta,link,svg,math'
  ).forEach((node) => node.remove());
  template.content.querySelectorAll('*').forEach((node) => {
    for (const attribute of [...node.attributes]) {
      const name = attribute.name.toLowerCase();
      const content = attribute.value.trim();
      if (name.startsWith('on') || name === 'srcdoc' || name === 'style') {
        node.removeAttribute(attribute.name);
      } else if ((name === 'href' || name === 'src') && !/^(https?:|mailto:|#)/i.test(content)) {
        node.removeAttribute(attribute.name);
      }
    }
  });
  return redact(template.innerHTML);
}

function getPageContent() {
  const html = sanitizeHtml(document.documentElement.outerHTML);
  const text = redact(document.body?.innerText || '').slice(0, MAX_TEXT_LENGTH);
  return {
    title: redact(document.title).slice(0, 1000),
    url: window.location.href,
    content: html,
    textContent: text,
    timestamp: new Date().toISOString(),
    language: document.documentElement.lang || navigator.language,
    charset: document.characterSet,
    viewport: { width: window.innerWidth, height: window.innerHeight }
  };
}

function getSelectedContent() {
  const selection = window.getSelection();
  const text = redact(selection?.toString()?.trim()).slice(0, MAX_TEXT_LENGTH);
  if (!text) return null;
  const range = selection.getRangeAt(0);
  const container = range.commonAncestorContainer;
  const element = container.nodeType === Node.TEXT_NODE ? container.parentElement : container;
  const fragment = range.cloneContents();
  const wrapper = document.createElement('div');
  wrapper.appendChild(fragment);
  return {
    text,
    html: sanitizeHtml(wrapper.innerHTML),
    context: sanitizeHtml(element?.outerHTML || ''),
    url: window.location.href,
    title: redact(document.title).slice(0, 1000),
    timestamp: new Date().toISOString()
  };
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (sender.id !== chrome.runtime.id || message?.action === 'highlightSelection') {
    sendResponse({ error: 'Unsupported or unauthorized request' });
    return false;
  }
  try {
    if (message.action === 'getPageContent') sendResponse(getPageContent());
    else if (message.action === 'getSelectedContent') sendResponse(getSelectedContent());
    else sendResponse({ error: 'Unsupported extraction request' });
  } catch (error) {
    sendResponse({ error: `Extraction failed: ${error.message}` });
  }
  return false;
});
