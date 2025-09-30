from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, AuthenticationForm
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'password1', 'password2')
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user

class ProfileUpdateForm(UserChangeForm):
    password = None  # Şifre alanını gizle
    
    class Meta:
        model = CustomUser
        fields = [
            'username', 'email', 'first_name', 'last_name', 
            'bio', 'avatar', 'favorite_color', 
            'favorite_food', 'favorite_animal'
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'favorite_color': forms.TextInput(attrs={'placeholder': 'Mavi, kırmızı, yeşil...'}),
            'favorite_food': forms.TextInput(attrs={'placeholder': 'Pizza, makarna, döner...'}),
            'favorite_animal': forms.TextInput(attrs={'placeholder': 'Kedi, köpek, kuş...'}),
        }

class CustomAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'placeholder': 'Kullanıcı adı'})
        self.fields['password'].widget.attrs.update({'placeholder': 'Şifre'})

# views.py ile uyumluluk için alias
ProfileForm = ProfileUpdateForm