# Local application
from pos_pintar.models.master import Supplier

def tambah_supplier(data):
    """
    Add a new supplier to the database.

    Thus function validates that the supplier name is provided,
    then creates a new Supplier record with optional address,
    phone number, and supplier code.

    Args:
        data (dict): Dictionary containing supplier details:
            - "nama_suppplier" (str): Supplier name (required).
            - "alamat" (str, optional): Supplier address.
            - "no_hp" (str, optional): Supplier phone number.
            - "kode_supplier" (str, optional): Supplier code.
    
    Returns:
        Supplier: The created supplier object.
    
    Raises:
        ValueError: If supplier name is missing.
    """
    if not data.get("nama_supplier"):
        raise ValueError("Nama supplier wajib diisi.")
    return Supplier.objects.create(
        nama_supplier=data.get("nama_supplier"),
        alamat=data.get("alamat", ""),
        no_hp=data.get("no_hp", ""),
        kode_supplier=data.get("kode_supplier", "") # sementara disimpan di keterangan
    )

def edit_supplier(id_supplier, data):
    """
    Edit an existing supplier.

    This function updates supplier fields such as name, address,
    phone number, and code if provided in the data dictionary.
    If the supplier does not exist, it returns False.

    Args:
        id_supplier (int): Supplier ID.
        data (dict): Dictionary containing updated fields:
            - "nama_supplier" (str, optional): New supplier name.
            - "alamat" (str, optional): New supplier address.
            - "no_hp" (str, optional): New supplier phone number.
            - "kode_supplier" (str, optional): New supplier code.
    
    Returns:
        bool: True if the supplier was updated succesfully,
        False if the supplier does not exist.
    """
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
                supplier.kode_supplier = data[key]
    
    supplier.save()
    return True
