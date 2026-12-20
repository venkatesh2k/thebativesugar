const test = require('node:test');
const assert = require('node:assert/strict');
const contact = require('../api/contact.js');

const valid = { name: 'Test Visitor', email: 'visitor@example.com', phone: '',
  topic: 'Product information', message: 'Please share product details.' };

async function request(body, method = 'POST', type = 'application/json') {
  const result = { headers: {} };
  const res = {
    setHeader(key, value) { result.headers[key] = value; },
    status(code) { result.code = code; return this; },
    json(value) { result.body = value; return this; },
    end() { return this; }
  };
  await contact({ method, headers: { 'content-type': type }, body }, res);
  return result;
}

test('valid enquiry sends to configured recipient with visitor as reply-to', async () => {
  const originalFetch = global.fetch;
  const env = { ...process.env };
  Object.assign(process.env, { RESEND_API_KEY: 'test-key', CONTACT_FROM_EMAIL: 'sender@example.com',
    CONTACT_TO_EMAIL: 'am@thenativesugar.com' });
  let payload;
  global.fetch = async (url, options) => {
    assert.equal(url, 'https://api.resend.com/emails');
    payload = JSON.parse(options.body);
    return { ok: true };
  };
  try {
    assert.equal((await request(valid)).code, 200);
    assert.deepEqual(payload.to, ['am@thenativesugar.com']);
    assert.equal(payload.reply_to, valid.email);
    assert.equal((await request(new URLSearchParams(valid).toString(), 'POST',
      'application/x-www-form-urlencoded')).code, 303);
    assert.equal((await request({ ...valid, email: 'invalid' })).code, 400);
    assert.equal((await request(valid, 'GET')).code, 405);
    global.fetch = async () => ({ ok: false });
    assert.equal((await request(valid)).code, 502);
    delete process.env.RESEND_API_KEY;
    assert.equal((await request(valid)).code, 503);
    assert.equal((await request({ ...valid, 'bot-field': 'spam' })).code, 200);
  } finally {
    global.fetch = originalFetch;
    for (const key of ['RESEND_API_KEY', 'CONTACT_FROM_EMAIL', 'CONTACT_TO_EMAIL']) {
      if (env[key] === undefined) delete process.env[key]; else process.env[key] = env[key];
    }
  }
});
