// The form remains readable and downloadable when clipboard access is unavailable.
(() => {
  const button = document.getElementById('copy');
  const form = document.getElementById('form-text');
  const feedback = document.getElementById('feedback');
  button.hidden = false;
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(form.textContent);
      feedback.textContent = 'Short form copied.';
    } catch {
      form.focus();
      const selection = window.getSelection();
      if (selection) {
        selection.selectAllChildren(form);
        feedback.textContent = 'The form is selected. Choose Copy, or press Ctrl+C or Command+C.';
      } else {
        feedback.textContent = 'Select the form to copy it, or download the text file.';
      }
    }
  });
})();
