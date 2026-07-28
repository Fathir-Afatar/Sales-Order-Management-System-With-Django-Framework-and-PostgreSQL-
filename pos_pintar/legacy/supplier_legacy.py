from pos_pintar.models.master import Supplier

def hapus_supplier(id_supplier):
    """
    Deprecated: This function is no longer used.
    """
    Supplier.objects.filter(id_supplier=id_supplier).delete()

def semua_supplier():
    """
    Deprecated: This function is no longer used.
    """
    return list(Supplier.objects.all().values())

def ambil_supplier():
    """
    Deprecated: This function is no longer used.
    """
    return list(Supplier.objects.all().values("id", "nama"))
