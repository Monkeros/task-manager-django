from django.db import models
from django.conf import settings
from django.utils import timezone

# --- ČÍSELNÍKY (Kategorie) ---

class Pozice(models.Model):
    nazev_pozice = models.CharField(max_length=100, unique=True, null=False)

    class Meta:
        verbose_name_plural = "Pozice"

    def __str__(self):
        return self.nazev_pozice

class RoleSystem(models.Model):
    nazev_role = models.CharField(max_length=100, unique=True, null=False)

    class Meta:
        verbose_name_plural = "Role (Systém)"

    def __str__(self):
        return self.nazev_role

class RoleProjekt(models.Model):
    nazev_role = models.CharField(max_length=100, unique=True, null=False)

    class Meta:
        verbose_name_plural = "Role (Projekt)"

    def __str__(self):
        return self.nazev_role

class RoleUkol(models.Model):
    nazev_role = models.CharField(max_length=100, unique=True, null=False)

    class Meta:
        verbose_name_plural = "Role (Úkol)"

    def __str__(self):
        return self.nazev_role

class Opravneni(models.Model):
    nazev_opravneni = models.CharField(max_length=100, unique=True, null=False)
    popis = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        verbose_name_plural = "Oprávnění"

    def __str__(self):
        return self.nazev_opravneni

class Priorita(models.Model):
    nazev_priority = models.CharField(max_length=50, unique=True, null=False)

    class Meta:
        verbose_name_plural = "Priority"

    def __str__(self):
        return self.nazev_priority

class StavUkolu(models.Model):
    nazev_stavu = models.CharField(max_length=50, unique=True, null=False)

    class Meta:
        verbose_name_plural = "Stavy úkolů"

    def __str__(self):
        return self.nazev_stavu

class Stitek(models.Model):
    nazev_stitku = models.CharField(max_length=50, unique=True, null=False)

    class Meta:
        verbose_name = "Štítek"
        verbose_name_plural = "Štítky"
        ordering = ['nazev_stitku']

    def __str__(self):
        return self.nazev_stitku


# --- HLAVNÍ TABULKY ---
# Poznámka: Django má svůj vlastní User model (auth.User).
# Pro školní projekt je ale jednodušší použít tvůj vlastní,
# aby přesně odpovídal diagramu.

class Uzivatel(models.Model):
    email = models.EmailField(max_length=255, unique=True, null=False)
    jmeno = models.CharField(max_length=100, null=False)
    prijmeni = models.CharField(max_length=100, null=False)
    heslo_hash = models.CharField(max_length=255, null=False) # V reálu bys použil Django Auth

    # Vazby 1:N
    role_system = models.ForeignKey(RoleSystem, on_delete=models.PROTECT, null=False)
    pozice = models.ForeignKey(Pozice, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.email

class Projekt(models.Model):
    nazev = models.CharField(max_length=255, null=False)
    popis = models.TextField(null=True, blank=True)
    datum_vytvoreni = models.DateTimeField(auto_now_add=True) # null True pro migraci dočasně #null true smazáno
    termin = models.DateField(null=True, blank=True)
    datum_dokonceni = models.DateTimeField(null=True, blank=True)

    # Vazba M:N na uživatele (přes asociační tabulku)
    prirazeni_uzivatele = models.ManyToManyField(
        Uzivatel,
        through='PrirazeniProjektu',
        related_name='projekty'
    )

    def __str__(self):
        return self.nazev

class Ukol(models.Model):
    nazev = models.CharField(max_length=255, null=False)
    popis = models.TextField(null=True, blank=True)
    datum_vytvoreni = models.DateTimeField(auto_now_add=True)
    termin = models.DateField(null=True, blank=True)
    datum_dokonceni = models.DateTimeField(null=True, blank=True)

    # Vazby 1:N
    projekt = models.ForeignKey(Projekt, on_delete=models.CASCADE) # Úkol patří projektu
    priorita = models.ForeignKey(Priorita, on_delete=models.PROTECT)
    stav = models.ForeignKey(StavUkolu, on_delete=models.PROTECT)

    autor = models.ForeignKey(
        Uzivatel, 
        on_delete=models.SET_NULL,  # Pokud smažeme autora, úkol zůstane (jen bez autora)
        null=True,                  # DŮLEŽITÉ: Povolíme, aby staré úkoly neměly autora
        blank=True,
        related_name="vytvorene_ukoly" # Jak najít úkoly z pohledu uživatele
    )

    # Vazby M:N
    prirazeni_uzivatele = models.ManyToManyField(
        Uzivatel,
        through='PrirazeniUkolu',
        related_name='ukoly'
    )
    stitky = models.ManyToManyField(
        Stitek,
        through='UkolStitek',
        related_name='ukoly'
    )
    
    def __str__(self):
        return self.nazev

class Komentar(models.Model):
    text = models.TextField(null=False)
    datum_vytvoreni = models.DateTimeField(auto_now_add=True) # Zde chceme i čas

    # Vazby 1:N
    ukol = models.ForeignKey(Ukol, on_delete=models.CASCADE)
    autor = models.ForeignKey(Uzivatel, on_delete=models.CASCADE)

    def __str__(self):
        return f"Komentář od {self.autor.email} k úkolu {self.ukol.id}"


# --- ASOCIAČNÍ TABULKY (M:N) ---

class RoleSystemOpravneni(models.Model):
    role_system = models.ForeignKey(RoleSystem, on_delete=models.CASCADE)
    opravneni = models.ForeignKey(Opravneni, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('role_system', 'opravneni')
        verbose_name_plural = "Oprávnění rolí systému"

class PrirazeniProjektu(models.Model):
    uzivatel = models.ForeignKey(Uzivatel, on_delete=models.CASCADE)
    projekt = models.ForeignKey(Projekt, on_delete=models.CASCADE)
    role_projekt = models.ForeignKey(RoleProjekt, on_delete=models.PROTECT) # Extra data
    datum_prirazeni = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ('uzivatel', 'projekt')
        verbose_name_plural = "Přiřazení k projektům"

class PrirazeniUkolu(models.Model):
    uzivatel = models.ForeignKey(Uzivatel, on_delete=models.CASCADE)
    ukol = models.ForeignKey(Ukol, on_delete=models.CASCADE)
    role_ukol = models.ForeignKey(RoleUkol, on_delete=models.PROTECT) # Extra data

    class Meta:
        unique_together = ('uzivatel', 'ukol', 'role_ukol')
        verbose_name_plural = "Přiřazení k úkolům"
        
class UkolStitek(models.Model):
    ukol = models.ForeignKey(Ukol, on_delete=models.CASCADE)
    stitek = models.ForeignKey(Stitek, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('ukol', 'stitek')
        verbose_name_plural = "Štítky na úkolech"

class Aktivita(models.Model):
    """
    Centrální deník událostí pro 'Poslední aktivita' na dashboardu.
    """
    # Typy událostí, které budeme sledovat
    TYP_VYTVORENI = 'vytvoreni'
    TYP_KOMENTAR = 'komentar'
    TYP_SMAZANI = 'smazani'
    
    TYP_CHOICES = [
        (TYP_VYTVORENI, 'Vytvoření úkolu'),
        (TYP_KOMENTAR, 'Komentář'),
        (TYP_SMAZANI, 'Smazání úkolu'),
    ]

    typ = models.CharField(max_length=20, choices=TYP_CHOICES)
    datum = models.DateTimeField(default=timezone.now)
    
    # Kdo to udělal
    autor = models.ForeignKey(Uzivatel, on_delete=models.CASCADE, related_name="akce_autora")
    
    # Ke kterému projektu se to váže
    projekt = models.ForeignKey(Projekt, on_delete=models.CASCADE, related_name="aktivity_projektu")
    
    # Popisný text (např. název smazaného úkolu nebo text komentáře)
    text_obsah = models.TextField(blank=True)
    
    # Text, který se zobrazí u odkazu (např. "Úkol: Opravit chybu")
    popis_odkazu = models.CharField(max_length=255, blank=True)
    
    # Přímý odkaz (URL) na detail. Bude prázdný pro smazané úkoly.
    url_odkaz = models.CharField(max_length=500, null=True, blank=True)

    class Meta:
        ordering = ['-datum'] # Budou se řadit od nejnovějších

    def __str__(self):
        return f'[{self.projekt.nazev}] {self.autor.email} - {self.get_typ_display()}'