from django.contrib.auth.models import AbstractUser
from django.db import models
import uuid

class CustomUser(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    bio = models.TextField(blank=True, null=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    
    # Yeni profil alanları
    favorite_color = models.CharField(max_length=50, blank=True, null=True, verbose_name="Sevdiğiniz Renk")
    favorite_food = models.CharField(max_length=100, blank=True, null=True, verbose_name="Sevdiğiniz Yemek")
    favorite_animal = models.CharField(max_length=50, blank=True, null=True, verbose_name="Sevdiğiniz Hayvan")
    
    def __str__(self):
        return self.username

class Message(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=True)
    text = models.TextField()
    embedding = models.BinaryField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=128, default="default", db_index=True)
    # İnsan (kullanıcı) mesajı mı, yoksa asistan (AI) mesajı mı?
    is_ai = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        who = "AI" if self.is_ai else (self.user.username if self.user_id else "User")
        preview = (self.text or "")[:50]
        return f"{who}: {preview}"