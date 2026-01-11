import pandas as pd
from pos_pintar.models.master import Member
from django.db import models
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.contrib import messages
import openpyxl # type: ignore
from django.http import HttpResponse

def tambah_member(request):
    if request.method == "POST":
        nama = request.POST.get("nama")
        kode_member = request.POST.get("kode_member")
        influencer_id = request.POST.get("influncer_id")

        if not nama or not kode_member:
            messages.error(request, "Nama dan kode member wajib diisi.")
            return redirect("member_add")
        
        if Member.objects.filter(kode_member=kode_member).exists():
            messages.error(request, "Kode member sudah digunakan.")
            return redirect("member_add")
        
        influencer = None
        if influencer_id:
            influencer = Member.objects.filter(pk=influencer_id).first()
        
        Member.objects.create(
            nama=nama,
            alamat=request.POST.get("alamat"),
            no_hp=request.POST.get("no_hp"),
            tipe=request.POST.get("tipe"),
            ranting=request.POST.get("ranting"),
            kode_member=kode_member,
            influencer=influencer
        )
        messages.success(request, "Member berhasil ditambahkan")
        return redirect("member_list")

def update_member(id_member, nama, no_hp, alamat, tipe, ranting, kode_member, influencer_id=None):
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
    Member.objects.get(pk=id_member).delete()

def semua_member():
    return list(Member.objects.values(
        'id_member', 'nama', 'no_hp', 'alamat', 'tipe', 'ranting', 'kode_member', 'influencer_id'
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
    ).values('id_member', 'nama', 'no_hp', 'alamat', 'tipe', 'ranting', 'kode_member', 'influencer_id')
    return list(hasil)

def semua_member_dropdown():
    return [f"{m.id_member} - {m.nama}" for m in Member.objects.all()]

def member_list(request):
    tipe = request.GET.get('tipe')
    ranting = request.GET.get('ranting')
    keyword = request.GET.get('q')
    influencer_id = request.GET.get('influencer_id')

    members = Member.objects.select_related("influencer").all()
    if tipe:
        members = members.filter(tipe=tipe)
    if ranting:
        members = members.filter(ranting=ranting)
    if keyword:
        members = members.filter(Q(nama__icontains=keyword) | Q(no_hp__icontains=keyword))
    if influencer_id:
        members = members.filter(influencer_id=influencer_id)

    jumlah_member = members.count()
    tipe_values = Member.objects.exclude(tipe__isnull=True).exclude(tipe="").values_list('tipe', flat=True).distinct()
    ranting_values = Member.objects.exclude(ranting__isnull=True).exclude(ranting="").values_list('ranting', flat=True).distinct()
    influencer_values = Member.objects.filter(influencer__isnull=False).values_list('influencer_id', flat=True).distinct()

    context = {
        "members": members,
        "jumlah_member": jumlah_member,
        "tipe_values": tipe_values,
        "ranting_values": ranting_values,
        "influencer_values": Member.objects.filter(id_member__in=influencer_values).select_related("influencer"),
        "tipe_selected": tipe,
        "ranting_selected": ranting,
        "influencer_selected": influencer_id,
    }

    return render(request, 'member/list.html', context)

def member_filter():
    all_member = Member.objects.all()
    tipe_values = sorted(set(m.tipe for m in all_member if m.tipe))
    ranting_values = sorted(set(m.ranting for m in all_member if m.ranting))
    return tipe_values, ranting_values

def member_form(request, id_member=None):
    tipe_values, ranting_values = member_filter()
    member_list = Member.objects.all()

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
        influencer_id = request.POST.get('influencer_id')
        member.influencer = Member.objects.filter(pk=influencer_id).first() if influencer_id else None
        member.save()
        messages.success(request, "Data Member berhasil diperbarui." if id else "Member berhasil ditambahkan.")
        return redirect('member_list')

    return render(request, 'member/form.html', {
        'member': member,
        'tipe_values': tipe_values,
        'ranting_values': ranting_values,
        'member_list': member_list
    })

def import_member(request):
    if request.method == "POST":
        file = request.FILES.get("file")
        if not file:
            messages.error(request, "File tidak ditemukan.")
            return redirect("import_member")

        try:
            df = pd.read_excel(file) if file.name.endswith(".xlsx") else pd.read_csv(file)
            required = {"Kode Member", "Nama", "Nomor HP", "Alamat", "Tipe", "Ranting"}
            if not required.issubset(df.columns):
                messages.error(request, "Format kolom salah.")
                return redirect("import_member")

            count = 0
            for _, row in df.iterrows():
                try:
                    Member.objects.create(
                        nama=row["Nama"],
                        no_hp=row["Nomor HP"],
                        alamat=row["Alamat"],
                        tipe=row["Tipe"],
                        ranting=row["Ranting"],
                        kode_member=row["Kode Member"] if pd.notna(row["Kode Member"]) else None,
                        influencer=Member.objects.filter(kode_member=row["Influencer"]).first() if "Influencer" in df.columns else None
                    )
                    count += 1
                except Exception as e:
                    print("[ERROR]", row["Nama"], e)

            messages.success(request, f"{count} member berhasil diimport.")
            return redirect("member_list")
        except Exception as e:
            messages.error(request, f"Gagal import: {e}")
    return render(request, "member/import.html")

def hapus_member(request, id_member):
    try:
        Member.objects.get(pk=id_member).delete()
        messages.success(request, "Member berhasil dihapus.")
    except Exception as e:
        messages.error(request, f"Gagal hapus: {e}")
    return redirect('member_list')

def export_member_excel_modul_member(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Member"
    # Header Kolom
    ws.append(["Kode", "Nama", "No HP", "Alamat", "Tipe", "Ranting", "Influencer"])
    # isi data dari database
    for member in Member.objects.select_related("influencer").all():
        ws.append([
            member.kode_member,
            member.nama,
            member.no_hp,
            member.alamat,
            member.tipe,
            member.ranting,
            member.influencer.nama if member.influencer else ""
        ])
    # Response sebagai file Excel
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response['Content-Disposition'] = 'attachment; filename=members.xlsx'
    wb.save(response)
    return response