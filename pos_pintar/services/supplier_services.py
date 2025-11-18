from pos_pintar.models.master import Supplier

def tambah_supplier(data):
    if not data.get("nama_supplier"):
        raise ValueError("Nama supplier wajib diisi.")
    return Supplier.objects.create(
        nama_supplier=data.get("nama_supplier"),
        alamat=data.get("alamat", ""),
        no_hp=data.get("no_hp", ""),
        kode_supplier=data.get("kode_supplier", "") # sementara disimpan di keterangan
    )

def edit_supplier(id_supplier, data):
    supplier = Supplier.objects.filter(id_supplier=id_supplier).first()
    if not supplier:
        return False
    for key in ["nama_supplier", "alamat", "no_hp", "kode_supplier"]:
        if key in data and data[key] is not None:
            if key == "nama_supplier":
                supplier.nama_supplier = data[key]
            elif key == "alamat":
                supplier.alamat = data[key]
            elif key == "no_hp":
                supplier.no_hp = data[key]
            elif key == "kode_supplier":
                supplier.kode_supplier = data[key] # simpan di keterangan
    
    supplier.save()
    return True

def hapus_supplier(id_supplier):
    Supplier.objects.filter(id_supplier=id_supplier).delete()

def semua_supplier():
    return list(Supplier.objects.all().values())

def ambil_supplier():
    return list(Supplier.objects.all().values("id", "nama"))
