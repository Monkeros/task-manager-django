# v souboru taskmanager/forms.py

from django import forms
from django.forms import widgets
from .models import Komentar, Ukol, Projekt, Uzivatel, PrirazeniProjektu, PrirazeniUkolu, RoleUkol



class KomentarForm(forms.ModelForm):
    """
    Formulář pro vytvoření nového komentáře.
    """
    class Meta:
        model = Komentar  # Říkáme: "Tento formulář bude pracovat s modelem Komentar"
        
        # Políčka, která chceme, aby uživatel vyplnil:
        fields = ['text'] 
        
        # Nastavení, jak se mají políčka chovat:
        widgets = {
            'text': forms.Textarea(attrs={
                'rows': 3, 
                'placeholder': 'Napište svůj komentář...'
            }),
        }
        
        # Popisek políčka (co se zobrazí nad ním)
        labels = {
            'text': 'Nový komentář',
        }


class UkolForm(forms.ModelForm):
    """
    Formulář pro vytvoření a úpravu úkolu.
    Styly jsou přidány v metodě __init__.
    """
    class Meta:
        model = Ukol
        # 1. Toto je klíčové - seznam polí, která se mají zobrazit
        fields = ['nazev', 'popis', 'priorita', 'termin', 'stav', 'stitky']
        
        # 2. Definujeme widgety, které mění typ (datum, checkboxy)
        widgets = {
            'stitky': forms.CheckboxSelectMultiple,
            'popis': forms.Textarea(attrs={'rows': 5}),
            'termin': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }
        
        # 3. Říkáme, že pole nejsou povinná (pro validaci)
        extra_kwargs = {
            'termin': {'required': False},
            'stitky': {'required': False},
            'popis': {'required': False},
        }

    # 4. Metoda __init__ přidá Bootstrap třídy
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Přidáme Bootstrap třídy
        self.fields['nazev'].widget.attrs.update({'class': 'form-control'})
        self.fields['popis'].widget.attrs.update({'class': 'form-control'})
        self.fields['priorita'].widget.attrs.update({'class': 'form-select'})
        self.fields['stav'].widget.attrs.update({'class': 'form-select'})

        # Pole pro termín (už má 'type=date', přidáme 'class')
        self.fields['termin'].widget.attrs.update({'class': 'form-control'})

        # Štítky necháme na pokoji, Bootstrap si s nimi poradí
        self.fields['stitky'].required = False 

        if 'stav' in self.fields:
            self.fields['stav'].empty_label = "Vyberte stav"



class ProjektForm(forms.ModelForm):
    """
    Formulář pro vytvoření nového projektu.
    """
    class Meta:
        model = Projekt
        # Datum vytvoření a dokončení se doplní samo,
        # uživatel vyplní jen toto:
        fields = ['nazev', 'popis', 'termin', 'datum_dokonceni']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Přidáme Bootstrap třídy
        self.fields['nazev'].widget.attrs.update({'class': 'form-control'})
        self.fields['popis'].widget.attrs.update({'class': 'form-control', 'rows': 4})
        
        # Pole pro termín
        if 'termin' in self.fields:
            self.fields['termin'].widget = forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'}, # Přidána třída
                format='%Y-%m-%d'
            )
            self.fields['termin'].required = False
            
        # Pole pro datum dokončení
        if 'datum_dokonceni' in self.fields:
            self.fields['datum_dokonceni'].widget = forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'}, # Přidána třída
                format='%Y-%m-%d'
            )
            self.fields['datum_dokonceni'].label = "Datum dokončení"
            self.fields['datum_dokonceni'].required = False




class RegistrationForm(forms.Form):
    """
    Formulář pro veřejnou registraci nového uživatele.
    """
    email = forms.EmailField(label="Email", required=True)
    jmeno = forms.CharField(label="Jméno", max_length=100, required=True)
    prijmeni = forms.CharField(label="Příjmení", max_length=100, required=True)
    
    password = forms.CharField(label="Heslo", widget=forms.PasswordInput, required=True)
    password_confirm = forms.CharField(label="Potvrzení hesla", widget=forms.PasswordInput, required=True)

    def clean_email(self):
        # Kontrola, jestli email (username) už neexistuje v Django Auth
        from django.contrib.auth.models import User
        email = self.cleaned_data.get('email')
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("Tento email je již zabraný. Zkuste se přihlásit.")
        return email

    def clean_password_confirm(self):
        # Kontrola, jestli se hesla shodují
        password = self.cleaned_data.get('password')
        password_confirm = self.cleaned_data.get('password_confirm')
        
        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError("Hesla se neshodují.")
        return password_confirm
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Přidáme Bootstrap třídy
        self.fields['email'].widget.attrs.update({'class': 'form-control'})
        self.fields['jmeno'].widget.attrs.update({'class': 'form-control'})
        self.fields['prijmeni'].widget.attrs.update({'class': 'form-control'})
        self.fields['password'].widget.attrs.update({'class': 'form-control'})
        self.fields['password_confirm'].widget.attrs.update({'class': 'form-control'})
    




class PrirazeniProjektuForm(forms.ModelForm):
    """
    Formulář pro přiřazení uživatele k projektu.
    Automaticky filtruje uživatele, kteří už jsou přiřazeni.
    """
    class Meta:
        model = PrirazeniProjektu
        fields = ['uzivatel', 'role_projekt']
        
    def __init__(self, *args, **kwargs):
        # Musíme přijmout instanci projektu (kterou nám pošle View)
        self.projekt = kwargs.pop('projekt', None)
        super().__init__(*args, **kwargs)

        # PŘIDÁME TŘÍDY PRO BOOTSTRAP:
        self.fields['uzivatel'].widget.attrs.update({'class': 'form-select'})
        self.fields['role_projekt'].widget.attrs.update({'class': 'form-select'})
        
        # 1. Změníme políčko 'uzivatel' na rozbalovací seznam
        # a v něm omezíme výběr
        if self.projekt:
            # 2. Zjistíme ID všech uživatelů, kteří už jsou v tomto projektu
            assigned_user_ids = self.projekt.prirazeni_uzivatele.all().values_list('id', flat=True)
            
            # 3. Změníme queryset, aby vyloučil přiřazené uživatele
            self.fields['uzivatel'].queryset = Uzivatel.objects.exclude(id__in=assigned_user_ids)

        # Doplníme popisky polí
        self.fields['uzivatel'].label = "Uživatel k přiřazení"
        self.fields['role_projekt'].label = "Role v projektu"




class PrirazeniUkoluForm(forms.ModelForm):
    """
    Formulář pro přiřazení uživatele k úkolu.
    Nabízí pouze uživatele, kteří jsou členy daného projektu
    a ještě nejsou přiřazeni k tomuto úkolu.
    """
    class Meta:
        model = PrirazeniUkolu
        fields = ['uzivatel', 'role_ukol']
        
    def __init__(self, *args, **kwargs):
        # Musíme přijmout instanci úkolu (kterou nám pošle View)
        self.ukol = kwargs.pop('ukol', None)
        super().__init__(*args, **kwargs)

        # PŘIDÁME TŘÍDY PRO BOOTSTRAP:
        self.fields['uzivatel'].widget.attrs.update({'class': 'form-select'})
        self.fields['role_ukol'].widget.attrs.update({'class': 'form-select'})
        
        if self.ukol:
            # 1. Najdeme projekt, do kterého úkol patří
            projekt = self.ukol.projekt
            
            # 2. Najdeme ID uživatelů, kteří už jsou na tomto úkolu
            assigned_user_ids = self.ukol.prirazeni_uzivatele.all().values_list('id', flat=True)
            
            # 3. Změníme queryset:
            #    Nabídneme jen uživatele, kteří jsou členy projektu,
            #    A ZÁROVEŇ nejsou už na tomto úkolu.
            self.fields['uzivatel'].queryset = projekt.prirazeni_uzivatele.all().exclude(
                id__in=assigned_user_ids
            )

        self.fields['uzivatel'].label = "Uživatel k přiřazení"
        self.fields['role_ukol'].label = "Role na úkolu"




class NovyUkolForm(forms.ModelForm):
    """
    Speciální formulář POUZE pro vytvoření nového úkolu.
    NEOBSAHUJE pole 'stav', protože to se nastaví automaticky.
    """
    class Meta:
        model = Ukol
        # Všimni si: 'stav' tady chybí
        fields = ['nazev', 'popis', 'priorita', 'termin', 'stitky'] 
        
        widgets = {
            'stitky': forms.CheckboxSelectMultiple,
            'popis': forms.Textarea(attrs={'rows': 5}),
            'termin': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }
        
        extra_kwargs = {
            'termin': {'required': False},
            'stitky': {'required': False},
            'popis': {'required': False},
        }

    # Přidáme Bootstrap třídy (stejně jako u UkolForm)
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['nazev'].widget.attrs.update({'class': 'form-control'})
        self.fields['popis'].widget.attrs.update({'class': 'form-control'})
        self.fields['priorita'].widget.attrs.update({'class': 'form-select'})
        self.fields['termin'].widget.attrs.update({'class': 'form-control'})
        self.fields['stitky'].required = False