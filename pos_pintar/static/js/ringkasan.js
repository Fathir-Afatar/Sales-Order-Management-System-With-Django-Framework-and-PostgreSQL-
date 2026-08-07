/**
 * Initialize sortable lists after the DOM content is fully loaded.
 *
 * This event handler sets up Sortable.js on two lists:
 * - "sortablePembeli" for buyer items.
 * - "sortableBarang" for product items.
 *
 * Behavior:
 * - Enables drag-and-drop reordering with smooth animation.
 * - Applies a ghost class ("bg-light") to the dragged element.
 *
 * @event DOMContentLoaded
 * @listens Document#DOMContentLoaded
 */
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

/**
 * Enable drag-and-drop reordering of summary cards.
 *
 * This event handler initializes custom drag-and-drop logic
 * for elements inside the "cardContainer". It allows users
 * to rearrange cards by dragging them.
 *
 * Behavior:
 * - On dragstart: marks the dragged card and reduces opacity.
 * - On dragend: restores opacity.
 * - On dragover: allows dropping by preventing default behavior.
 * - On dragenter: highlights potential drop targets.
 * - On dragleave: removes highlight from non-targets.
 * - On drop: inserts the dragged card before the target card.
 *
 * @event DOMContentLoaded
 * @listens Document#DOMContentLoaded
 */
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

