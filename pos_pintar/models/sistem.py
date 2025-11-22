from django.db import models

class LogSistem(models.Model):
    waktu = models.DateTimeField(auto_now_add=True)
    level = models.CharField(max_length=20)  # INFO, ERROR, DEBUG
    pesan = models.TextField()
    sumber = models.CharField(max_length=100, blank=True, null=True)  # opsional: nama modul/fungsi
    id = models.BigAutoField(primary_key=True)
    class Meta:
        db_table = 'log_sistem'