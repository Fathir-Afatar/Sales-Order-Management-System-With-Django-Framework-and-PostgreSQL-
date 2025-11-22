import pandas as pd
from pos_pintar.models.master import Member
from django.db import models
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.contrib import messages

def tambah_member(nama, alamat=None, nomor=None, tipe=None, ranting=None, kode_member=None):
    if not nama or not kode_member:
        raise ValueError("Nama dan kode member wajib diisi")
    Member.objects.create(
        nama=nama,
        alamat=alamat,
        no_hp=nomor,
        tipe=tipe,
        ranting=ranting,
        kode_member=kode_member
    )

def update_member(id_member, nama, no_hp, alamat, tipe, ranting, kode_member):
    if not id_member or not nama or not kode_member:
        raise ValueError("ID, Nama, dan Kode Member wajib diisi")
    member = Member.objects.get(pk=id_member)
    member.nama = nama
    member.no_hp = no_hp
    member.alamat = alamat
    member.tipe = tipe
    member.ranting = ranting
    member.kode_member = kode_member
    member.save()

def hapus_member(id_member):
    Member.objects.get(pk=id_member).delete()

def semua_member():
    return list(Member.objects.values(
        'id_member', 'nama', 'no_hp', 'alamat', 'tipe', 'ranting', 'kode_member'
    ))

def ambil_by_kode_member(kode_member):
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
    hasil = Member.objects.filter(
        models.Q(nama__icontains=keyword) | models.Q(no_hp__icontains=keyword)
    ).values('id_member', 'nama', 'no_hp', 'alamat', 'tipe', 'ranting', 'kode_member')
    return list(hasil)

def semua_member_dropdown():
    return [f"{m.id_member} - {m.nama}" for m in Member.objects.all()]

def member_list(request):
    tipe = request.GET.get('tipe')
    ranting = request.GET.get('ranting')
    keyword = request.GET.get('q')

    members = Member.objects.all()
    if tipe:
        members = members.filter(tipe=tipe)
    if ranting:
        members = members.filter(ranting=ranting)
    if keyword:
        members = Member.objects.filter(Q(nama__icontains=keyword) | Q(no_hp__icontains=keyword))
    jumlah_member = members.count()
    tipe_values = Member.objects.exclude(tipe__isnull=True).exclude(tipe="").values_list('tipe', flat=True).distinct()
    ranting_values = Member.objects.exclude(ranting__isnull=True).exclude(ranting="").values_list('ranting', flat=True).distinct()

    context = {
        "members": members,
        "jumlah_member": jumlah_member,
        "tipe_values": tipe_values,
        "ranting_values": ranting_values,
        "tipe_selected": tipe,
        "ranting_selected": ranting,
    }

    return render(request, 'member/list.html', context)

def member_filter():
    all_member = Member.objects.all()
    tipe_values = sorted(set(m.tipe for m in all_member if m.tipe))
    ranting_values = sorted(set(m.ranting for m in all_member if m.ranting))
    return tipe_values, ranting_values

def member_form(request, id_member=None):
    tipe_values, ranting_values = member_filter()

    if id_member:
        member = get_object_or_404(Member, pk=id_member)
    else: member = Member()

    if request.method == 'POST':
        member.nama = request.POST.get('nama')
        member.no_hp = request.POST.get('no_hp')
        member.alamat = request.POST.get('alamat')
        member.tipe = request.POST.get('tipe')
        member.ranting = request.POST.get('ranting')
        member.kode_member = request.POST.get('kode_member')
        member.save()
        messages.success(request, "Data Member berhasil diperbarui." if id else "Member berhasil ditambahkan.")
        return redirect('member_list')

    return render(request, 'member/form.html', {
        'member': member,
        'tipe_values': tipe_values,
        'ranting_values': ranting_values
    })

def import_member(request):
    if request.method == 'POST':
        print("POST keys:", request.POST.keys())
        print("POST confirm:", request.POST.get("confirm"))
        print("Session keys:", request.session.keys())

        if 'preview' in request.POST:
            file = request.FILES.get('file')
            if not file:
                messages.error(request, "File tidak ditemukan.")
                return redirect('import_member')
            
            try:
                if file.name.endswith('.xlsx'):
                    df = pd.read_excel(file)

                else:
                    df = pd.read_csv(file)
                df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]
                required = {"kode_member", "nama", "nomor_hp", "alamat", "tipe", "ranting"}
                print("Kolom Excel:", df.columns)
                if not required.issubset(df.columns):
                    messages.error(request, "Format kolom salah.")
                    return redirect('import_member')
                request.session['import_data'] = df.to_dict(orient='records') # simpan di session
                
                return render(request, 'member/import_preview.html', {'data': df.to_dict(orient='records')})
            
            except Exception as e:
                messages.error(request, f"Gagal membaca file: {e}")
                return redirect('import_member')
        elif 'confirm' in request.POST:
                data = request.session.get('import_data')
                if not data:
                    messages.error(request, "Tidak ada data untuk diimport.")
                    return redirect('import_member')

                count = 0
                for row in data:
                    try:
                        Member.objects.create(
                            nama=row["nama"],
                            no_hp=row["nomor_hp"],
                            alamat=row.get("alamat", ""),
                            tipe=row["tipe"],
                            ranting=row["ranting"],
                            # kode member pakai _id untuk foreign key
                            kode_member_id=row.get("kode_member") if row.get("kode_member") else None
                        )
                        count += 1
                    except Exception as e:
                        print("[ERROR]", row.get("nama", "Unkown"), e)
                del request.session['import_data']
                messages.success(request, f"{count} member berhasil diimport.")
                return redirect('member_list')
        
    return render(request, 'member/import.html')

def hapus_member(request, id):
    try:
        Member.objects.get(pk=id).delete()
        messages.success(request, "Member berhasil dihapus.")
    except Exception as e:
        messages.error(request, f"Gagal hapus: {e}")
    return redirect('member_list')
