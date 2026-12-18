(function () {
  const form = document.getElementById('ContactForm');
  if (!form) return;
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const details = new FormData(form);
    const topic = String(details.get('topic') || 'Enquiry');
    const body = [
      'Name: ' + details.get('name'),
      'Email: ' + details.get('email'),
      'Phone: ' + (details.get('phone') || 'Not provided'),
      'Enquiry type: ' + topic,
      '',
      String(details.get('message') || '')
    ].join('\n');
    window.location.href = 'mailto:thenativesugar@gmail.com?subject=' +
      encodeURIComponent('The Native Sugar — ' + topic) + '&body=' + encodeURIComponent(body);
  });
})();
