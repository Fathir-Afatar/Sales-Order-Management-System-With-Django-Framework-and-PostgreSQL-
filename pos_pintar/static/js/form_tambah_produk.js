document.getElementById("kode_produk").addEventListener("blur", function() {
    const kode = this.value.trim();
    const errorField = document.getElementById("kode_produk_error");

    if (kode) {
        fetch(`/produk/check_kode/?kode=${encodeURIComponent(kode)}`)
            .then(response => response.json())
            .then(data => {
                if (data.exists) {
                    errorField.textContent = "Kode produk sudah dipakai, silakan gunakan kode lain.";
                } else {
                    errorField.textContent = "";
                }
            })
            .catch(err => {
                errorField.textContent = "Terjadi kesalahan saat memeriksa kode.";
            });
    } else {
        errorField.textContent = "Kode produk wajib diisi.";
    }
});