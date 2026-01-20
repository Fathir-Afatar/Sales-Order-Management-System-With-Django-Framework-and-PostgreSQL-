document.addEventListener("DOMContentLoaded", function() {
  const select = document.getElementById("categorySelect");
  const descBox = document.getElementById("categoryDescription");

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

