/**
 * Validate the "kode_produk" field on blur event.
 *
 * This event handler checks whether the entered product code is already in use.
 * It sends a request to `/produk/check_kode/` with the provided code and updates
 * the error field with a success or error message accordingly.
 *
 * Behavior:
 * - If the field is empty, shows an info message that the product code is required.
 * - If the code exists, shows an error message indicating the code is already used.
 * - If the code is available, clears the error field.
 * - If an error occurs during fetch, shows a warning message.
 *
 * @event blur
 * @listens HTMLInputElement#blur
 */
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