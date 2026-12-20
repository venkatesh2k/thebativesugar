// Vercel Node.js Function. Email credentials stay on the server.
module.exports = async function contact(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed.' });
  }

  const contentType = String(req.headers['content-type'] || '').split(';')[0].trim().toLowerCase();
  if (!['application/json', 'application/x-www-form-urlencoded'].includes(contentType)) {
    return res.status(415).json({ error: 'Unsupported content type.' });
  }

  let body = req.body;
  if (typeof body === 'string') {
    try {
      body = contentType === 'application/json'
        ? JSON.parse(body)
        : Object.fromEntries(new URLSearchParams(body));
    } catch {
      return res.status(400).json({ error: 'Invalid submission.' });
    }
  }
  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return res.status(400).json({ error: 'Invalid submission.' });
  }
  const field = (name) => typeof body[name] === 'string' ? body[name].trim() : '';
  const name = field('name');
  const email = field('email');
  const phone = field('phone');
  const topic = field('topic');
  const message = field('message');
  const topics = ['Product information', 'Order or delivery', 'Wholesale and bulk supply', 'Other enquiry'];
  if (field('bot-field')) return res.status(200).json({ ok: true });
  if (!name || name.length > 120 || email.length > 254 ||
      !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ||
      phone.length > 40 || !topics.includes(topic) || !message || message.length > 5000) {
    return res.status(400).json({ error: 'Please check your enquiry details.' });
  }

  const { RESEND_API_KEY, CONTACT_FROM_EMAIL, CONTACT_TO_EMAIL } = process.env;
  if (!RESEND_API_KEY || !CONTACT_FROM_EMAIL || !CONTACT_TO_EMAIL) {
    return res.status(503).json({ error: 'Email delivery is temporarily unavailable.' });
  }
  try {
    const response = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: {
        Authorization: 'Bearer ' + RESEND_API_KEY,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        from: CONTACT_FROM_EMAIL,
        to: [CONTACT_TO_EMAIL],
        reply_to: email,
        subject: 'The Native Sugar enquiry — ' + topic,
        text: ['Name: ' + name, 'Email: ' + email, 'Phone: ' + (phone || 'Not provided'),
          'Enquiry type: ' + topic, '', message].join('\n')
      }),
      signal: AbortSignal.timeout(10000)
    });
    if (!response.ok) throw new Error('Delivery failed');
  } catch {
    return res.status(502).json({ error: 'Email delivery is temporarily unavailable.' });
  }

  if (contentType === 'application/x-www-form-urlencoded') {
    res.setHeader('Location', '/pages/contact/?sent=1');
    return res.status(303).end();
  }
  return res.status(200).json({ ok: true });
};
