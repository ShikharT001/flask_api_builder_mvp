(function () {
  const fieldRows = document.getElementById('fieldRows');
  const addFieldBtn = document.getElementById('addFieldBtn');
  if (!fieldRows || !addFieldBtn) return;

  function syncIndexes() {
    const rows = fieldRows.querySelectorAll('.field-row');
    rows.forEach((row, index) => {
      const checkbox = row.querySelector('input[type="checkbox"]');
      if (checkbox) checkbox.value = String(index);
    });
  }

  function createRow() {
    const row = document.createElement('div');
    row.className = 'field-row';
    row.innerHTML = `
      <input type="text" name="field_name[]" placeholder="field_name" required>
      <select name="field_type[]">
        <option value="string">string</option>
        <option value="int">int</option>
        <option value="float">float</option>
        <option value="boolean">boolean</option>
        <option value="date">date</option>
      </select>
      <label class="checkbox-wrap"><input type="checkbox" name="field_required[]"> Required</label>
      <button class="btn danger remove-field" type="button">Remove</button>
    `;
    row.querySelector('.remove-field').addEventListener('click', () => {
      row.remove();
      syncIndexes();
    });
    fieldRows.appendChild(row);
    syncIndexes();
  }

  addFieldBtn.addEventListener('click', createRow);

  fieldRows.addEventListener('click', (event) => {
    if (event.target.classList.contains('remove-field')) {
      event.target.closest('.field-row').remove();
      syncIndexes();
    }
  });

  syncIndexes();
})();
