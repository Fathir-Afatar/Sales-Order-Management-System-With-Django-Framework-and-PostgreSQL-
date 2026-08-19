# Third-party
import openpyxl

def build_helper_member_excel(members):
    """
    Create Excel Workbook contains member data.
    Args:
        members (QuerySet): List of members with influecer.
    Returns:
        Workbook: openpyxl Workbook ready to save.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Member"

    # Header kolom
    ws.append(["Kode", "Nama", "No HP", "Alamat", "Tipe",
               "Ranting", "Influencer"])

    # Isi data
    for member in members:
        ws.append([
            member.kode_member,
            member.nama,
            member.no_hp,
            member.alamat,
            member.tipe,
            member.ranting,
            member.influencer.nama if member.influencer else ""
        ])

    return wb
