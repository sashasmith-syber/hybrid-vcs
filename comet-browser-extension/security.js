// Comet security helpers. Page content is untrusted data.

const MAX_TEXT_LENGTH = 2 * 1024 * 1024;
const MAX_HTML_LENGTH = 10 * 1024 * 1024;

const SECRET_PATTERNS = [
  /\bAKIA[0-9A-Z]{16}\b/g,
  /\bgh[pousr]_[A-Za-z0-9_]{20,}\b/g,
  /\bsk-[A-Za-z0-9_-]{20,}\b/g,
  /\bBearer\s+[A-Za-z0-9._~+/=-]{20,}\b/gi,
  /\b(?:password|passwd|secret|token|api[_-]?key)\s*[:=]\s*["']?[^"' \r\n]{8,}/gi
];

export function redactSecrets(value) {
  let result = String(value ?? '');
  for (const pattern of SECRET_PATTERNS) {
    result = result.replace(pattern, '[REDACTED]');
  }
  return result;
}

export function sanitizeText(value, maxLength = MAX_TEXT_LENGTH) {
  const normalized = String(value ?? '')
    .normalize('NFKC')
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F\u200B-\u200D\uFEFF]/g, '');
  return redactSecrets(normalized.slice(0, maxLength));
}

export function sanitizeHtml(value) {
  const html = String(value ?? '').slice(0, MAX_HTML_LENGTH);
  const template = document.createElement('template');
  template.innerHTML = html;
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
  return redactSecrets(template.innerHTML);
}

export function isAllowedVcsEndpoint(endpoint) {
  try {
    const url = new URL(endpoint);
    return url.protocol === 'http:' && url.hostname === 'localhost' && url.port === '8081';
  } catch {
    return false;
  }
}
