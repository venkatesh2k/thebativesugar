(function () {
  const form = document.getElementById('ContactForm');
  if (!form) return;
  const status = document.getElementById('contact-status');
  const button = form.querySelector('button[type="submit"]');
  if (new URLSearchParams(window.location.search).get('sent') === '1') {
    status.textContent = 'Thank you. Your enquiry has been sent successfully.';
  }
  form.addEventListener('submit', async function (event) {
    event.preventDefault();
    if (!form.reportValidity() || button.disabled) return;
    button.disabled = true;
    status.textContent = 'Sending your enquiry…';
    try {
      const body = Object.fromEntries(new FormData(form));
      const response = await fetch(form.action, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
      if (!response.ok) throw new Error('Submission failed');
      form.reset();
      status.textContent = 'Thank you. Your enquiry has been sent successfully.';
    } catch {
      status.textContent = 'Your enquiry could not be sent. Please try again or email thenativesugar@gmail.com.';
    } finally {
      button.disabled = false;
    }
  });
})();
