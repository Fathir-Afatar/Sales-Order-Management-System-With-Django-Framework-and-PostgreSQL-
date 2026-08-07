/**
 * Initialize category description behavior after the DOM content is fully loaded.
 *
 * This event handler sets up the category selection logic:
 * - Retrieves the category select element and description box.
 * - Updates the description box based on the selected option.
 * - Ensures the description is shown on initial load and updated whenever
 *   the user changes the selection.
 *
 * @event DOMContentLoaded
 * @listens Document#DOMContentLoaded
 */
document.addEventListener("DOMContentLoaded", function() {
  const select = document.getElementById("categorySelect");
  const descBox = document.getElementById("categoryDescription");
  
  /**
   * Update the category description box based on the selected option.
   *
   * This function retrieves the "data-description" attribute from the currently
   * selected option in the category select element and displays it in the
   * description box. If no description is available, the box is cleared.
   *
   * @returns {void} No return value; updates the DOM directly.
   */
  function updateDescription() {
    const selected = select.options[select.selectedIndex];
    const desc = selected.getAttribute("data-description");
    descBox.textContent = desc ? desc : "";
  }

  // update saat pertama kali load
  updateDescription();

  // update setiap kali user ganti pilihan
  select.addEventListener("change", updateDescription);
});

