/**
 * Validate the "kode_member" field on blur event.
 *
 * This event handler checks whether the entered member code is already in use.
 * It sends a request to `/member/check_kode/` with the provided code and updates
 * the error field with a success or error message accordingly.
 *
 * Behavior:
 * - If the field is empty, shows an info alert that the code is required.
 * - If the code exists, shows a danger alert indicating the code is already used.
 * - If the code is available, shows a success alert.
 * - If an error occurs during fetch, shows a warning alert.
 *
 * @event blur
 * @listens HTMLInputElement#blur
 */
document.getElementById("kode_member").addEventListener("blur", function() {
    const kode = this.value.trim();
    const errorField = document.getElementById("kode_member_error");

    if (kode) {
        fetch(`/member/check_kode/?kode=${encodeURIComponent(kode)}`)
            .then(response => response.json())
            .then(data => {
                if (data.exists) {
                    errorField.innerHTML = `
                        <div class="alert alert-danger mt-2 p-2" role="alert">
                            ⚠️ Kode member sudah dipakai, silakan gunakan kode lain.
                        </div>`;
                } else {
                    errorField.innerHTML = `
                        <div class="alert alert-success mt-2 p-2" role="alert">
                            ✅ Kode member tersedia.
                        </div>`;
                }
            })
            .catch(err => {
                errorField.innerHTML = `
                    <div class="alert alert-warning mt-2 p-2" role="alert">
                        Terjadi kesalahan saat memeriksa kode.
                    </div>`;
            });
    } else {
        errorField.innerHTML = `
            <div class="alert alert-info mt-2 p-2" role="alert">
                ℹ️ Kode member wajib diisi.
            </div>`;
    }
});
