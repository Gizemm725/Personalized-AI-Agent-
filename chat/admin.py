from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Message

class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'first_name', 'last_name', 'favorite_color', 'is_staff']
    list_filter = ['is_staff', 'is_superuser', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['username']
    
    fieldsets = UserAdmin.fieldsets + (
        ('Ek Bilgiler', {
            'fields': ('bio', 'avatar', 'favorite_color', 'favorite_food', 'favorite_animal')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Ek Bilgiler', {
            'fields': ('email', 'bio', 'avatar', 'favorite_color', 'favorite_food', 'favorite_animal')
        }),
    )

class MessageAdmin(admin.ModelAdmin):
    list_display = ['user', 'text_preview', 'timestamp', 'session_id']
    list_filter = ['timestamp', 'session_id', 'user']
    search_fields = ['text', 'user__username']
    readonly_fields = ['timestamp']
    
    def text_preview(self, obj):
        return obj.text[:50] + "..." if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Mesaj Önizleme'

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Message, MessageAdmin)