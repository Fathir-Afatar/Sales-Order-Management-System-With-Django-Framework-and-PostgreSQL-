from django.db import models

class User(models.Model):
    id_user = models.AutoField(primary_key=True)
    username = models.TextField(blank=True, null=True)
    password_hash = models.TextField(blank=True, null=True)
    role = models.TextField(blank=True, null=True)
    nama = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'user'