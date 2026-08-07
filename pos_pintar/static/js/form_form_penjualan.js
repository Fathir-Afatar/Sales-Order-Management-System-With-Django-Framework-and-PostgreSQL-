/**
 * Copy the contents of "flat nota" tables (Produk and HPP) into the clipboard.
 *
 * This function retrieves rows from two HTML tables: "flatNotaProduk" and "flatNotaHpp".
 * It concatenates their cell values into tab-separated text and copies it to the clipboard.
 * If the secure clipboard API is unavailable, it falls back to using a hidden textarea.
 *
 * Alerts are shown to indicate success or failure.
 */
function copyFlatNota() {
  console.log("Fungsi copyFlatNota dipanggil!");

  // Ambil dua tabel: produk & hpp
  const produkTable = document.getElementById("flatNotaProduk");
  const hppTable = document.getElementById("flatNotaHpp");

  if (!produkTable && !hppTable) {
    alert("Tabel flat nota tidak ditemukan.");
    return;
  }

  let text = "";

  // Gabungkan isi tabel produk
  if (produkTable) {
    for (let row of produkTable.rows) {
      let cells = [];
      for (let cell of row.cells) {
        cells.push(cell.innerText.trim());
      }
      text += cells.join("\t") + "\n";
    }
  }

  // Tambahkan isi tabel HPP
  if (hppTable) {
    for (let row of hppTable.rows) {
      let cells = [];
      for (let cell of row.cells) {
        cells.push(cell.innerText.trim());
      }
      text += cells.join("\t") + "\n";
    }
  }

  // Copy ke clipboard
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(() => {
      alert("✅ Flat nota berhasil disalin ke clipboard!");
    }).catch(err => {
      alert("❌ Gagal menyalin: " + err);
    });
  } else {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand("copy");
      alert("✅ Flat nota berhasil disalin (fallback)!");
    } catch (err) {
      alert("❌ Gagal menyalin (fallback): " + err);
    }
    document.body.removeChild(textarea);
  }
}

/**
 * Copy the contents of the "flat nota Excel" table into the clipboard.
 *
 * This function retrieves rows from the HTML table "flatNotaExcel" (skipping the header row).
 * It concatenates cell values into tab-separated text and copies it to the clipboard.
 * If the secure clipboard API is unavailable, it falls back to using a hidden textarea.
 *
 * Alerts are shown to indicate success or failure.
 */
function copyFlatNotaExcel() {
  const table = document.getElementById("flatNotaExcel");
  if (!table) {
    alert("Tabel flat nota Excel tidak ditemukan.");
    return;
  }

  let text = "";
  for (let i = 1; i< table.rows.length; i++) {
    let row = table.rows[i];
    let cells = [];
    for (let cell of row.cells) {
      cells.push(cell.innerText.trim());
    }
    text += cells.join("\t") + "\n";
  }

  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(() => {
      alert("✅ Flat nota Excel berhasil disalin ke clipboard!");
    }).catch(err => {
      alert("❌ Gagal menyalin: " + err);
    });
  } else {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand("copy");
      alert("✅ Flat nota Excel berhasil disalin (fallback)!");
    } catch (err) {
      alert("❌ Gagal menyalin (fallback): " + err);
    }
    document.body.removeChild(textarea);
  }
}