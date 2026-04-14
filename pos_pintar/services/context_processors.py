from pos_pintar.models.pengaturan import PengaturanUmum

def pengaturan_umum(request):
    pengaturan = PengaturanUmum.objects.first()
    return {'pengaturan': pengaturan}