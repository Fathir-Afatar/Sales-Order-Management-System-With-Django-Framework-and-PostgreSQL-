# Third-party
import pandas as pd
import openpyxl # type: ignore

# Django
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.contrib import messages
from django.http import HttpResponse
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.models.master import Member, Kelurahan
from pos_pintar.services import member_services

def tambah_member(request):
    """
    handle adding a new member.

    This view processes POST requests to create a new Member record.
    It validates required fields (nama and member code), checks for
    duplicates codes, and optionally links an influencer. On success,
    it redirects to the member list.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters for member details.

    Returns:
        HttpResponseRedirect: Redirect to 'member_list' on success,
        or back to 'member_add' with error messages.
    """
    if request.method == "POST":
        nama = request.POST.get("nama")
        kode_member = request.POST.get("kode_member")
        influencer_id = request.POST.get("influncer_id")

        if not nama or not kode_member:
            messages.error(request, _("Nama dan kode member wajib diisi."))
            return redirect("member_add")
        
        if Member.objects.filter(kode_member=kode_member).exists():
            messages.error(request, _("Kode member sudah digunakan."))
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
        messages.success(request, _("Member berhasil ditambahkan"))
        return redirect("member_list")

@login_required
def member_list(request):
    """
    Render the member list view.

    This view retrieves all members and applies optional filters
    by type, branch (ranting), keyword, or influencer. It also
    prepares distinc values for filter dropwdowns.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters:
            - "tipe" (str, optional): Filter by member type.
            - "ranting" (str, optional): Filter b y branch.
            - "q" (str, optional): Keyword search (name or phone).
            - "influencer_id" (int, optional): Filter by influencer.
    
    Returns:
        HttpResponse: Rendered HTML page 'member/list.html' with
        context including members, filters, and counts.
    """
    tipe = request.GET.get('tipe')
    ranting = request.GET.get('ranting')
    keyword = request.GET.get('q')
    influencer_id = request.GET.get('influencer_id')

    members = Member.objects.select_related("influencer").all().order_by("nama")
    if tipe:
        members = members.filter(tipe=tipe)
    if ranting:
        members = members.filter(ranting=ranting)
    if keyword:
        members = members.filter(Q(nama__icontains=keyword) | 
                                 Q(no_hp__icontains=keyword))
    if influencer_id:
        members = members.filter(influencer_id=influencer_id)

    jumlah_member = members.count()
    tipe_values = Member.objects.exclude(tipe__isnull=True).exclude(
        tipe="").values_list('tipe', flat=True).distinct()
    ranting_values = Member.objects.exclude(
        ranting__isnull=True).exclude(ranting="").values_list(
            'ranting', flat=True).distinct()
    influencer_values = Member.objects.filter(
        influencer__isnull=False).values_list(
            'influencer_id', flat=True).distinct()

    context = {
        "members": members,
        "jumlah_member": jumlah_member,
        "tipe_values": tipe_values,
        "ranting_values": ranting_values,
        "influencer_values": Member.objects.filter(
            id_member__in=influencer_values).select_related("influencer"),
        "tipe_selected": tipe,
        "ranting_selected": ranting,
        "influencer_selected": influencer_id,
    }

    return render(request, 'member/list.html', context)

@login_required
def member_form(request, id_member=None):
    """
    Render the member form view for adding or editing a member.

    This view displays a form to create or update a Member record.
    It validates duplicate member codes and allows linking to an
    influencer. On successful submission, it saves the member and
    redirects to the member list.

    Args:
        request (HttpRequest): the incoming HTTP request containing
            GET or POST parameters.
        id_member (int, optional): Member ID for editing. If None,
            a new member is created.
    
    Returns:
        HttpRespinse: Rendered HTML page 'member/form.html' with
        form context, or redirect to 'member_list' after save.
    """
    tipe_values, ranting_values = member_services.member_filter()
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
        kode_member = request.POST.get('kode_member')

        # validasi duplikat kode_member
        if Member.objects.filter(
            kode_member=kode_member).exclude(pk=id_member).exists():
            messages.error(request, _(
                "Kode member sudah digunakan, silakan pilih kode lain."))
            return render(request, "member/form.html", {
                'member': member,
                'tipe_values': tipe_values,
                'ranting_values': ranting_values,
                'member_list': member_list
            })
        
        member.kode_member = kode_member
        influencer_id = request.POST.get('influencer_id')
        member.influencer = Member.objects.filter(
            pk=influencer_id).first() if influencer_id else None
        member.save()
        messages.success(request, _("Data Member berhasil diperbarui.") if 
                         id else _("Member berhasil ditambahkan."))
        return redirect('member_list')

    return render(request, 'member/form.html', {
        'member': member,
        'tipe_values': tipe_values,
        'ranting_values': ranting_values,
        'member_list': member_list
    })

@login_required
def import_member(request):
    """
    Handle importing members from Excel or CSV file.

    This view supports two actions:
        - "preview": Load the uploaded file, validate required columns,
            and show a preview of the firts 10 rows.
        - "import": Create Member records from the previewed data stored
            in session, then clear the preview.
    
    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters and uploaded file.
    
    Returns:
        HttpResponse: Rendered HTML page 'member/import.html' with
        preview context, or redirect to 'member_list' after import.
    """
    preview = None
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "preview" and request.FILES.get("file"):
            file = request.FILES["file"]
            df = pd.read_excel(file) if file.name.endswith(
                ".xlsx") else pd.read_csv(file)
            df.columns = [col.strip().replace(" ", "_") for col in df.columns]
            required = {"Kode_Member", "Nama", "Nomor_HP",
                        "Alamat", "Tipe", "Ranting"}
            if not required.issubset(df.columns):
                messages.error(request, _("Format kolom salah."))
                return redirect("import_member")

            preview = df.head(10).to_dict(orient="records")
            request.session["member_preview"] = df.to_dict(orient="records")
            return render(request, "member/import.html", {"preview": preview})

        elif action == "import":
            data_rows = request.session.get("member_preview", [])
            count = 0
            for idx, row in enumerate(data_rows):
                try:
                    Member.objects.create(
                        nama=row["Nama"],
                        no_hp=row["Nomor_HP"],
                        alamat=row["Alamat"],
                        tipe=row["Tipe"],
                        ranting=row["Ranting"],
                        kode_member=row["Kode_Member"] if pd.notna(
                            row["Kode_Member"]) else None,
                        influencer=Member.objects.filter(
                            kode_member=row.get("Influencer")
                            ).first() if "Influencer" in row else None
                    )
                    count += 1
                except Exception as e:
                    print("[ERROR]", row.get("Nama"), e)

            request.session.pop("member_preview", None)
            messages.success(request, _(
                "%(count)s member berhasil diimport.") % {"count": count})
            return redirect("member_list")

    return render(request, "member/import.html")

def hapus_member(request, id_member):
    """
    Delete a member by ID.

    This view attempts to delete a Member record. On success, it shows
    a success message; on failure, it shows an error message.

    Args:
        request (HttpRequest): The incoming HTTP request.
        id_member (int): Primary key of the member to delete.
    
    Returns:
        HttpResponseRedirect: Redirect to 'member_list'.
    """
    try:
        Member.objects.get(pk=id_member).delete()
        messages.success(request, _("Member berhasil dihapus."))
    except Exception as e:
        messages.error(request, _("Gagal import: %(error)s") % {"error": e})
    return redirect('member_list')

def export_member_excel_modul_member(request):
    """
    Export all members to an Excel file.

    This view generates an Excel workbook containing member data
    (code, name, phone, address, type, branch, influencer) and
    returns it as a downloadable response.

    Args:
        request (HttpRequest): The incoming HTTP request.
    
    Returns:
        HttpResponse: Excel file response with member data.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Member"
    # Header Kolom
    ws.append(["Kode", "Nama", "No HP", "Alamat", "Tipe",
               "Ranting", "Influencer"])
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

# Untuk kelurahan, CyberMap
@login_required
def list_kelurahan_member(request):
    """
    Deprecated: This function is no longer used.
    """
    members = Member.objects.select_related("kelurahan").all()
    return render(request, "member/list_kelurahan.html", {"members": members})

@login_required
def add_kelurahan(request):
    """
    Deprecated: This function is no longer used.
    """
    if request.method == "POST":
        nama = request.POST.get("nama")
        longitude = request.POST.get("longitude")
        latitude = request.POST.get("latitude")
        Kelurahan.objects.create(
            nama=nama, longitude=longitude, latitude=latitude)
        messages.success(request, _("Kelurahan baru berhasil ditambahkan."))
        return redirect("list_kelurahan")
    return render(request, "member/tambah_kelurahan.html")

@login_required
def list_kelurahan(request):
    """
    Deprecated: This function is no longer used.
    """
    kelurahans = Kelurahan.objects.all()
    return render(request, "member/daftar_kelurahan.html",
                  {"kelurahans": kelurahans})

@login_required
def edit_kelurahan_member(request, id_member):
    """
    Deprecated: This function is no longer used.
    """
    member = get_object_or_404(Member, pk=id_member)
    if request.method == "POST":
        kelurahan_id = request.POST.get("kelurahan_id")
        member.kelurahan = Kelurahan.objects.filter(pk=kelurahan_id).first()
        member.save()
        messages.success(request, _("Kelurahan berhasil diperbarui."))
        return redirect("list_kelurahan_member")
    return render(request, "member/edit_kelurahan.html", {
        "member": member,
        "kelurahans": Kelurahan.objects.all()})

@login_required
def import_kelurahan(request):
    """
    Deprecated: This function is no longer used.
    """
    if request.method == "POST" and request.FILES["file"]:
        df = pd.read_excel(request.FILES["file"])
        for _,  row in df.iterrows():
            Kelurahan.objects.get_or_create(
                nama=row["nama_kelurahan"],
                defaults={
                    "latitude": row["latitude"],
                    "longitude": row["longitude"]
                }
            )
        messages.success(request, _("Data kelurahan berhasil diimport."))
        return redirect("list_kelurahan")
    return render(request, "member/kelurahan_import.html")

@login_required
def edit_kelurahan(request, id_kelurahan):
    """
    Deprecated: This function is no longer used.
    """
    kelurahan = get_object_or_404(Kelurahan, pk=id_kelurahan)
    if request.method == "POST":
        kelurahan.nama = request.POST.get("nama")
        kelurahan.longitude = request.POST.get("longitude")
        kelurahan.latitude = request.POST.get("latitude")
        kelurahan.save()
        messages.success(request, _("Data kelurahan berhasil diperbarui."))
        return redirect("list_kelurahan")
    return render(request, "member/edit_daftar_kelurahan.html",
                  {"kelurahan": kelurahan})

def delete_kelurahan(request, id_kelurahan):
    """
    Deprecated: This function is no longer used.
    """
    kelurahan = get_object_or_404(Kelurahan, pk=id_kelurahan)
    kelurahan.delete()
    messages.success(request, _("Kelurahan berhasil dihapus."))
    return redirect("list_kelurahan")

@login_required
def member_detail(request, pk):
    """
    Render the member detail view.

    This view retrieves a specific member by primary key and renders
    the 'member/detail.html' template with member information.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): Primary key of the member.
    
    Returns:
        HttpResponse: Rendered HTML page with member details.
    """
    member = get_object_or_404(Member, pk=pk)
    return render(request, "member/detail.html", {"member": member})
