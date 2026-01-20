from pos_pintar.models.master import Supplier

def hapus_supplier(id_supplier):
    Supplier.objects.filter(id_supplier=id_supplier).delete()

def semua_supplier():
    return list(Supplier.objects.all().values())

def ambil_supplier():
    return list(Supplier.objects.all().values("id", "nama"))
