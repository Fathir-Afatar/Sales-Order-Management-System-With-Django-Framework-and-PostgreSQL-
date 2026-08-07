/**
 * Copy the flattened invoice ("flat nota") data into the clipboard.
 *
 * This function extracts product rows and footer values (subtotal and discount)
 * from an HTML table. It formats the data into tab-separated text suitable
 * for pasting into Excel.
 *
 * Behavior:
 * - Retrieves item quantity, product name, and subtotal from table rows.
 * - Appends the grand subtotal from the footer to the last item row.
 * - Adds discount information if available.
 * - Concatenates all rows into a single string and copies it to the clipboard.
 *
 * Alerts are shown to indicate success or failure.
 *
 * @returns {void} No return value; copies text directly to the clipboard.
 */
function copyFlatNota() {
  const rows = [];
  const tbody = document.querySelector("table tbody");
  const tfoot = document.querySelector("table tfoot");

  // --- ambil subtotal footer dulu ---
  let subtotalFooter = tfoot.querySelector("tr:nth-child(1) th:last-child").innerText
    .replace(/Rp\s?/,'')
    .replace(/\s/g,'')
    .replace(/,/g,'')
    .trim();
  if (subtotalFooter.endsWith('.0')) {
    subtotalFooter = subtotalFooter.slice(0, -2);
  }

  // --- baris detail barang ---
  const trs = tbody.querySelectorAll("tr");
  trs.forEach((tr, idx) => {
    const qty = tr.children[2].innerText.trim();       // kolom Qty
    const nama = tr.children[1].innerText.trim();      // kolom Nama Produk
    let subtotal = tr.children[4].innerText
      .replace(/Rp\s?/,'')
      .replace(/\s/g,'')
      .replace(/,/g,'')
      .trim();

    if (subtotal.endsWith('.0')) {
      subtotal = subtotal.slice(0, -2);
    }

    // baris terakhir item → tambahkan total di kolom 5
    if (idx === trs.length - 1) {
      rows.push(`${qty} ${nama}\t\t\t${subtotal}\t${subtotalFooter}`);
    } else {
      rows.push(`${qty} ${nama}\t\t\t${subtotal}\t`);
    }
  });

  // --- diskon bila ada ---
  const diskonLabel = tfoot.querySelector("tr:nth-child(2) th:first-child").innerText.trim();
  let diskonValue = tfoot.querySelector("tr:nth-child(2) th:last-child").innerText
    .replace(/Rp\s?/,'')
    .replace(/\s/g,'')
    .replace(/,/g,'')
    .trim();
  if (diskonValue.endsWith('.0')) {
    diskonValue = diskonValue.slice(0, -2);
  }
  // Diskon: isi col3 dan col5 dengan nilai diskon
  rows.push(`${diskonLabel}\t\t${diskonValue}\t\t${diskonValue}`);

  // --- gabungkan semua baris ---
  const textToCopy = rows.join("\n");

  navigator.clipboard.writeText(textToCopy).then(() => {
    alert("Flat nota berhasil dicopy ke clipboard! Tinggal paste ke Excel.");
  }).catch(err => {
    alert("Gagal copy: " + err);
  });
}