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
