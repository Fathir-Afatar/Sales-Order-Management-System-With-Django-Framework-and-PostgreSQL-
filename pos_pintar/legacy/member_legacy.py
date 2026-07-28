# semua fungsi disini tidak digunakan, hanya disimpan.
from pos_pintar.models.master import Member
from django.db import models

def update_member(id_member, nama, no_hp, alamat, tipe, ranting, kode_member, influencer_id=None):
    """
    Deprecated: This function is no longer used.
    """
    if not id_member or not nama or not kode_member:
        raise ValueError("ID, Nama, dan Kode Member wajib diisi")
    member = Member.objects.get(pk=id_member)
    member.nama = nama
    member.no_hp = no_hp
    member.alamat = alamat
    member.tipe = tipe
    member.ranting = ranting
    member.kode_member = kode_member
    if influencer_id:
        member.influencer = Member.objects.filter(pk=influencer_id).first()
    else:
        member.influencer = None
    member.save()

def hapus_member(id_member):
    """
    Deprecated: This function is no longer used.
    """
    Member.objects.get(pk=id_member).delete()


def semua_member():
    """
    Deprecated: This function is no longer used.
    """
    return list(Member.objects.values(
        'id_member', 'nama', 'no_hp', 'alamat', 'tipe', 'ranting', 'kode_member', 'influencer_id'
    ))

def ambil_by_kode_member(kode_member):
    """
    Deprecated: This function is no longer used.
    """
    try:
        member = Member.objects.get(kode_member=kode_member)
        return {
            'id_member': member.id_member,
            'nama': member.nama,
            'no_hp': member.no_hp,
            'tipe': member.tipe,
            'ranting': member.ranting,
            'kode_member': member.kode_member
        }
    except Member.DoesNotExist:
        return None
    
def cari_member(keyword):
    """
    Deprecated: This function is no longer used.
    """
    hasil = Member.objects.filter(
        models.Q(nama__icontains=keyword) | models.Q(no_hp__icontains=keyword)
    ).values('id_member', 'nama', 'no_hp', 'alamat', 'tipe', 'ranting', 'kode_member', 'influencer_id')
    return list(hasil)

def semua_member_dropdown():
    """
    Deprecated: This function is no longer used.
    """
    return [f"{m.id_member} - {m.nama}" for m in Member.objects.all()]
