from django.contrib import admin
from .models import Produk, Kategori, TransaksiPenjualan, TransaksiPembelian, DetailPenjualan, DetailPembelian, Member, Supplier, Pengeluaran, LogStok, LogHargaBeliHargaJual, User
from .models.produk import Paket, PaketItem
# Register your models here.

@admin.register(Produk)
class ProdukAdmin(admin.ModelAdmin):
    list_display = ('nama_produk', 'kode_produk', 'kategori_produk', 'harga_jual', 'stok')
    search_fields = ('nama_produk', 'kode_produk')
    list_filter = ('kategori_produk',)
    ordering = ('nama_produk',)

@admin.register(Kategori)
class KategoriAdmin(admin.ModelAdmin):
    list_display = ('id_kategori', 'nama_kategori')
    search_fields = ('nama_kategori',)

@admin.register(TransaksiPenjualan)
class TransaksiPenjualanAdmin(admin.ModelAdmin):
    list_display = ('id_transaksi', 'tanggal', 'total_harga', 'metode_bayar', 'status')
    search_fields = ('nama_member', 'metode_bayar')
    list_filter = ('status', 'metode_bayar')
    date_hierarchy = 'tanggal'

@admin.register(TransaksiPembelian)
class TransaksiPembelianAdmin(admin.ModelAdmin):
    list_display = ('id_pembelian', 'tanggal', 'supplier', 'total_harga')
    search_fields = ('supplier__nama_supplier',)
    list_filter = ('supplier',)
    date_hierarchy = 'tanggal'

@admin.register(DetailPenjualan)
class DetailPenjualanAdmin(admin.ModelAdmin):
    list_display = ('nama_produk', 'jumlah', 'harga_satuan', 'diskon', 'subtotal')
    search_fields = ('nama_produk', 'catatan')
    list_filter = ('satuan',)

@admin.register(DetailPembelian)
class DetailPembelianAdmin(admin.ModelAdmin):
    list_display = ('kode_produk', 'qty', 'harga_beli', 'total')
    search_fields = ('kode_produk',)

@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('nama', 'no_hp', 'tipe', 'kode_member')
    search_fields = ('nama', 'kode_member')
    list_filter = ('tipe',)

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('nama_supplier', 'no_hp', 'kode_supplier')
    search_fields = ('nama_supplier', 'kode_supplier')

@admin.register(Pengeluaran)
class PengeluaranAdmin(admin.ModelAdmin):
    list_display = ('tanggal', 'nama_pengeluaran', 'nominal', 'kategori')
    search_fields = ('nama_pengeluaran', 'kategori')
    list_filter = ('kategori',)
    date_hierarchy = 'tanggal'

@admin.register(LogStok)
class LogStokAdmin(admin.ModelAdmin):
    list_display = ('produk', 'tanggal', 'stok_awal', 'stok_akhir', 'jenis_perubahan')
    search_fields = ['jenis_perubahan']
    date_hierarchy = 'tanggal'

@admin.register(LogHargaBeliHargaJual)
class LogHargaAdmin(admin.ModelAdmin):
    list_display = ('kode_produk', 'harga_beli', 'harga_jual', 'tanggal')
    search_fields = ('kode_produk',)
    date_hierarchy = 'tanggal'

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'role', 'nama')
    search_fields = ('username', 'nama')
    list_filter = ('role',)

# Inline untuk menambahkan produk ke dalam paket
class PaketItemInline(admin.TabularInline):
    model = PaketItem
    extra = 1   # jumlah baris kosong default untuk input baru

@admin.register(Paket)
class PaketAdmin(admin.ModelAdmin):
    list_display = ("nama_paket", "kode_paket", "mode_harga", "harga_manual")
    inlines = [PaketItemInline]

# Produk tetap ada di admin, biar bisa diatur sendiri
@admin.register(Produk)
class ProdukAdmin(admin.ModelAdmin):
    list_display = ("nama_produk", "kode_produk", "harga_jual", "harga_beli", "stok")

