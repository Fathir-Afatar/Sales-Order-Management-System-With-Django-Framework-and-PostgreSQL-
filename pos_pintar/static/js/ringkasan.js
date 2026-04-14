document.addEventListener("DOMContentLoaded", function() {
  new Sortable(document.getElementById('sortablePembeli'), {
    animation: 150,
    ghostClass: 'bg-light'
  });

  new Sortable(document.getElementById('sortableBarang'), {
    animation: 150,
    ghostClass: 'bg-light'
  });
});

// static/js/ringkasan.js
document.addEventListener("DOMContentLoaded", () => {
  const container = document.getElementById("cardContainer");
  let dragged;

  container.addEventListener("dragstart", e => {
    if (e.target.closest(".col-md-3")) {
      dragged = e.target.closest(".col-md-3");
      e.target.style.opacity = 0.5;
    }
  });

  container.addEventListener("dragend", e => {
    e.target.style.opacity = "";
  });

  container.addEventListener("dragover", e => {
    e.preventDefault();
  });

  container.addEventListener("dragenter", e => {
    const target = e.target.closest(".col-md-3");
    if (target && target !== dragged) {
      target.classList.add("drag-over");
    }
  });

  container.addEventListener("dragleave", e => {
    const target = e.target.closest(".col-md-3");
    if (target) {
      target.classList.remove("drag-over");
    }
  });

  container.addEventListener("drop", e => {
    e.preventDefault();
    const target = e.target.closest(".col-md-3");
    if (target && dragged !== target) {
      container.insertBefore(dragged, target);
    }
    target?.classList.remove("drag-over");
  });
});

