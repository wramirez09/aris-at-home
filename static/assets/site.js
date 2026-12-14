// Phone menu: the menu button opens and closes the main navigation.
document.querySelectorAll('.ar-menu').forEach(function (button) {
  var header = button.closest('header');
  button.addEventListener('click', function () {
    var open = header.classList.toggle('is-open');
    button.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  header.querySelectorAll('nav a').forEach(function (link) {
    link.addEventListener('click', function () {
      header.classList.remove('is-open');
      button.setAttribute('aria-expanded', 'false');
    });
  });
});

// Preview builds: the care request forms explain that they don't send, and point to the phone.
if (document.documentElement.getAttribute('data-preview') === '1') {
  document.querySelectorAll('form').forEach(function (form) {
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      var note = form.querySelector('.ar-preview-note');
      if (!note) {
        note = document.createElement('p');
        note.className = 'ar-preview-note';
        note.setAttribute('role', 'status');
        note.setAttribute('tabindex', '-1');
        form.appendChild(note);
      }
      note.innerHTML = 'This is a design preview, so this form doesn’t send anything. ' +
        'To talk about care now, call ARIS at <a href="tel:+17089344676">(708) 934-4676</a>.';
      note.focus();
    });
  });
}
