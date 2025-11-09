from django.urls import path
from . import views  # Importuj své "views"

urlpatterns = [
    # Když uživatel přijde na hlavní stránku (''), 
    # spusť funkci "seznam_ukolu" z views.py
    path('', views.dashboard_view, name='dashboard_home'),

    # Naše NOVÁ Kanban nástěnka (bývalý seznam_ukolu)
    path('projekt/<int:projekt_id>/kanban/', views.kanban_nastenka, name='kanban_nastenka'),

    path('projekty/', views.seznam_projektu, name='seznam_projektu'),  # Zobrazení seznamu projektů

    path('moje-ukoly/', views.moje_ukoly, name='moje_ukoly'),  # Zobrazení úkolů přidělených přihlášenému uživateli

    path('dashboard/', views.dashboard_view, name='dashboard'),  # Přidá URL pro dashboard

    path('kalendar/', views.calendar_view, name='kalendar'),  # Zobrazení kalendáře úkolů

    path('api/calendar-data/', views.calendar_data, name='calendar_data'),  # API endpoint pro data kalendáře

    path('projekt/novy/', views.novy_projekt, name='novy_projekt'),  # Vytvoření nového projektu

    path('projekt/<int:projekt_id>/smazat/', views.smazat_projekt, name='smazat_projekt'),  # Smazání projektu

    path('register/', views.register_view, name='register'), #  Registrace nového uživatele

    path('logout/', views.vlastni_logout, name='logout'),  # Přidá URL pro odhlášení uživatele

    path('ukol/<int:pk>/', views.detail_ukolu, name='detail_ukolu'),  # Detail úkolu

    path('ukol<int:pk>/priradit/', views.priradit_uzivatele_k_ukolu, name='priradit_uzivatele_k_ukolu'),  # Přiřazení uživatele k úkolu

    path('projekt/<int:projekt_id>/novy/', views.novy_ukol, name='novy_ukol'),  # Vytvoření nového úkolu v projektu

    path('projekt/<int:projekt_id>/upravit/', views.upravit_projekt, name='upravit_projekt'),  # Úprava projektu

    path('projekt/<int:projekt_id>/priradit/', views.priradit_uzivatele_k_projektu, name='priradit_uzivatele_k_projektu'),

    path('ukol/<int:pk>/upravit/', views.upravit_ukol, name='upravit_ukol'),  # Úprava úkolu

    path('ukol/<int:pk>/smazat/', views.smazat_ukol, name='smazat_ukol'),  # Smazání úkolu

    path('komentar/<int:komentar_id>/smazat', views.smazat_komentar, name='smazat_komentar'),  # Smazání komentáře

    path('logout/', views.vlastni_logout, name='vlastni_logout'),  # Přidá URL pro odhlášení uživatele


]