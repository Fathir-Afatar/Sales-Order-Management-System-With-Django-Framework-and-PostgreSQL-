/**
 * Update product price when the "produkInput" field changes.
 *
 * This event handler retrieves the selected product option from the datalist
 * and updates the hidden price input and display field accordingly.
 *
 * @event input
 * @listens HTMLInputElement#input
 */
document.getElementById('produkInput').addEventListener('input', function() {
  const val = this.value;
  const opt = document.querySelector(`#produkList option[value="${val}"]`);
  if (opt) {
    const harga = parseFloat(opt.dataset.harga) || 0;
    document.getElementById('hargaInput').value = harga;
    document.getElementById('hargaDisplay').value = Number(harga).toLocaleString('id-ID');
  } else {
    document.getElementById('hargaInput').value = '';
    document.getElementById('hargaDisplay').value = '';
  }
});

/**
 * Add a selected product to the purchase table.
 *
 * This function retrieves product code, name, quantity, and price
 * from the input fields and appends a new row to the purchase table.
 * It also calculates the subtotal and updates the total summary.
 *
 * @returns {void} No return value; updates the DOM directly.
 */
function tambahProduk() {
  const produkVal = document.getElementById('produkInput').value;
  const qty = parseInt(document.getElementById('qtyInput').value) || 0;
  const harga = parseFloat(document.getElementById('hargaInput').value) || 0;

  if (!produkVal) return;

  // cari option yang cocok di datalist
  const options = document.querySelectorAll('#produkList option');
  let kodeProduk = '';
  let namaProduk = '';
  options.forEach(opt => {
    if (opt.value === produkVal) {
      const parts = opt.value.split(' - ');
      kodeProduk = parts[0];
      namaProduk = parts[1];
    }
  });

  if (!kodeProduk) {
    const parts = produkVal.split(' - ');
    kodeProduk = parts[0];
    namaProduk = parts[1] || '';
  }

  const subtotal = qty * harga;

  const tableBody = document.querySelector('#produkTable tbody');
  const row = document.createElement('tr');
  row.innerHTML = `
    <td><input type="hidden" name="kode_produk" value="${kodeProduk}">${kodeProduk}</td>
    <td>${namaProduk}</td>
    <td><input type="hidden" name="qty_${kodeProduk}" value="${qty}">${qty}</td>
    <td><input type="hidden" name="harga_beli_${kodeProduk}" value="${harga}">
        Rp ${Number(harga).toLocaleString('id-ID')}</td>
    <td class="subtotal">${subtotal.toLocaleString('id-ID')}</td>
    <td><button type="button" class="btn btn-danger btn-sm" onclick="hapusProduk(this)">Hapus</button></td>
  `;
  tableBody.appendChild(row);

  updateTotal();

  document.getElementById('produkInput').value = '';
  document.getElementById('qtyInput').value = 1;
  document.getElementById('hargaInput').value = '';
}

/**
 * Recalculate and update the purchase table totals.
 *
 * This function sums all product subtotals, applies a discount percentage
 * if provided, and updates the table footer with subtotal, discount, and final total.
 *
 * @returns {void} No return value; updates the DOM directly.
 */
function updateTotal() {
  const subtotals = document.querySelectorAll('#produkTable tbody .subtotal');
  let subtotal = 0;
  subtotals.forEach(td => {
    const val = td.textContent.replace(/\./g, '').replace(/Rp\s?/g, '');
    subtotal += parseFloat(val) || 0; 
  });

  // ambil diskon persen dari input
  let diskonPersen = parseFloat(document.getElementById('diskonInput').value) || 0;

  // validasi: tidak boleh <0 atau >100
  if (diskonPersen < 0) diskonPersen = 0;
  if (diskonPersen > 100) diskonPersen = 100;

  const nominalDiskon = subtotal * diskonPersen / 100;
  const totalAkhir = subtotal - nominalDiskon;

  let tfoot = document.querySelector('#produkTable tfoot');
  if (!tfoot) {
    tfoot = document.createElement('tfoot');
    document.querySelector('#produkTable').appendChild(tfoot);
  }
  tfoot.innerHTML = `
    <tr>
      <th colspan="4" class="text-end">Subtotal</th>
      <th colspan="2">Rp ${subtotal.toLocaleString('id-ID')}</th>
    </tr>
    <tr>
      <th colspan="4" class="text-end">Diskon (${diskonPersen}%)</th>
      <th colspan="2">Rp ${nominalDiskon.toLocaleString('id-ID')}</th>
    </tr>
    <tr>
      <th colspan="4" class="text-end">Total Akhir</th>
      <th colspan="2">Rp ${totalAkhir.toLocaleString('id-ID')}</th>
    </tr>
  `;
}

/**
 * Remove a product row from the purchase table.
 *
 * This function deletes the selected row and recalculates the totals.
 *
 * @param {HTMLButtonElement} button - The delete button inside the row.
 * @returns {void} No return value; updates the DOM directly.
 */
function hapusProduk(button) {
  const row = button.closest('tr');
  row.remove();
  updateTotal();
}

/**
 * Validate the purchase form before submission.
 *
 * This event handler checks whether the purchase table contains at least one product.
 * If empty, prevents form submission and displays an alert box.
 *
 * @event submit
 * @listens HTMLFormElement#submit
 */
// validasi sebelum submit
document.getElementById("pembelianForm").addEventListener("submit", function(e) {
  const tableBody = document.querySelector('#produkTable tbody');
  const alertBox = document.getElementById("alertBox");
  if (tableBody.children.length === 0) {
    e.preventDefault();
    alertBox.classList.remove("d-none");
    alertBox.scrollIntoView({behavior: "smooth"});
  } else {
    alertBox.classList.add("d-none");
  }
});
