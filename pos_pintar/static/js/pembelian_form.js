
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

function updateTotal() {
  const subtotals = document.querySelectorAll('#produkTable tbody .subtotal');
  let subtotal= 0;
  subtotals.forEach(td => {
    const val = td.textContent.replace(/\./g, '').replace(/Rp\s?/g, ''); // ambil angka saja
    subtotal += parseFloat(val)  ||  0; 
  });
  // ambil diskon persen dari input
  const diskonPersen = parseFloat(document.getElementById('diskonInput').value) || 0;
  const nominalDiskon = subtotal * diskonPersen / 100;
  const totalAkhir = subtotal - nominalDiskon;

  // tampilkan di footer tabel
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

function hapusProduk(button) {
  const row = button.closest('tr');
  row.remove();
  updateTotal();
}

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
