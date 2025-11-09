from django.contrib import admin

# Importuj VŠECHNY své modely z models.py
from .models import (
    Pozice, RoleSystem, RoleProjekt, RoleUkol, Opravneni,
    Priorita, StavUkolu, Stitek, Uzivatel, Projekt, Ukol, Komentar,
    RoleSystemOpravneni, PrirazeniProjektu, PrirazeniUkolu, UkolStitek
)

# --- Jednoduché registrace (pro číselníky) ---
# Tohle jen řekne "ukaž mi je v adminu"

admin.site.register(Pozice)
admin.site.register(RoleSystem)
admin.site.register(RoleProjekt)
admin.site.register(RoleUkol)
admin.site.register(Opravneni)
admin.site.register(Priorita)
admin.site.register(StavUkolu)
admin.site.register(Stitek)

# --- Složitější registrace (pro hlavní modely) ---
# Tady si můžeme nastavit, jak se budou zobrazovat

@admin.register(Uzivatel)
class UzivatelAdmin(admin.ModelAdmin):
    list_display = ('email', 'jmeno', 'prijmeni', 'role_system', 'pozice')
    search_fields = ('email', 'prijmeni')

@admin.register(Projekt)
class ProjektAdmin(admin.ModelAdmin):
    list_display = ('nazev', 'datum_vytvoreni', 'termin', 'datum_dokonceni')
    list_filter = ('datum_vytvoreni',)
    search_fields = ('nazev',)

@admin.register(Ukol)
class UkolAdmin(admin.ModelAdmin):
    list_display = ('nazev', 'projekt', 'stav', 'priorita', 'termin')
    list_filter = ('stav', 'priorita', 'projekt')
    search_fields = ('nazev', 'popis')

@admin.register(Komentar)
class KomentarAdmin(admin.ModelAdmin):
    list_display = ('autor', 'ukol', 'datum_vytvoreni')
    list_filter = ('datum_vytvoreni',)

# --- Registrace M:N propojovacích tabulek ---
# Tyto většinou není potřeba registrovat, 
# ale můžeme, pokud je chceme vidět přímo

admin.site.register(RoleSystemOpravneni)
admin.site.register(PrirazeniProjektu)
admin.site.register(PrirazeniUkolu)
admin.site.register(UkolStitek)
