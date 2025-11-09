from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import logout
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import Http404
from .decorators import manager_required
from django.db import models
from django.utils import timezone
from django.http import JsonResponse
from django.db.models import F, Q
from django.contrib import messages
from django.urls import reverse
from operator import itemgetter
from django.template.defaultfilters import truncatewords
from .models import (
    Uzivatel, Projekt, Ukol, Komentar, PrirazeniUkolu, 
    StavUkolu, RoleUkol, PrirazeniProjektu, RoleProjekt, Pozice, RoleSystem, PrirazeniUkolu, RoleUkol, Aktivita
)
from .forms import KomentarForm, UkolForm, ProjektForm, RegistrationForm, PrirazeniProjektuForm, PrirazeniUkoluForm, NovyUkolForm

# ---
# Stránka 1: Seznam projektů (Tato už byla bezpečná)
# ---
@login_required
def seznam_projektu(request):
    """
    Zobrazí seznam projektů, na kterých je přihlášený uživatel přiřazený.
    """
    projekty_uzivatele = []
    aktualni_uzivatel = None
    
    try:
        aktualni_uzivatel = Uzivatel.objects.get(email=request.user.email)
        projekty_uzivatele = Projekt.objects.filter(
            prirazeni_uzivatele=aktualni_uzivatel
        ).distinct()
    except Uzivatel.DoesNotExist:
        pass 
    
    context = {
        'projekty': projekty_uzivatele,
        'uzivatel': aktualni_uzivatel,
    }
    return render(request, 'taskmanager/seznam_projektu.html', context)


# ---
# Stránka 2: Kanban nástěnka (TEĎ ZABEZPEČENO)
# ---
@login_required
def kanban_nastenka(request, projekt_id):
    """
    Zobrazí Kanban nástěnku.
    - Běžní uživatelé vidí jen své úkoly.
    - Manažeři vidí VŠECHNY úkoly v projektu.
    """
    
    # 1. BEZPEČNOST: Najdeme uživatele, nebo 404
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    
    # 2. BEZPEČNOST: Najdeme projekt, POUZE pokud je uživatel jeho členem
    projekt = get_object_or_404(
        Projekt.objects.filter(prirazeni_uzivatele=aktualni_uzivatel), 
        pk=projekt_id
    )
    
    # --- ZCELA NOVÁ LOGIKA TŘÍDĚNÍ ---
    
    
    # 3. Zjistíme, zda je uživatel Manažer
    is_manager = (aktualni_uzivatel.role_system.nazev_role == 'Manažer')

    # 4. Začneme základním dotazem: Všechny úkoly v tomto projektu
    vsechny_ukoly = Ukol.objects.filter(
        projekt=projekt
    ).select_related('projekt', 'stav', 'priorita').order_by('-datum_vytvoreni')

    # 5. PODMÍNKA: Pokud uživatel NENÍ Manažer, dotaz zúžíme
    if not is_manager:
        vsechny_ukoly = vsechny_ukoly.filter(
            prirazeni_uzivatele=aktualni_uzivatel
        ).distinct() # .distinct() je pojistka, kdyby byl přiřazen 2x

    # 6. Teď teprve roztřídíme finální sadu úkolů do sloupců
    ukoly_nove = vsechny_ukoly.filter(stav__nazev_stavu='Nový')
    ukoly_v_reseni = vsechny_ukoly.filter(stav__nazev_stavu='V řešení')
    ukoly_hotove = vsechny_ukoly.filter(stav__nazev_stavu='Hotovo')
    
    
    
    context = {
        'projekt': projekt,
        'ukoly_nove': ukoly_nove,
        'ukoly_v_reseni': ukoly_v_reseni,
        'ukoly_hotove': ukoly_hotove,
        'uzivatel': aktualni_uzivatel,
    }
    
    return render(request, 'taskmanager/seznam_ukolu.html', context)


# ---
# Stránka 3: Detail úkolu (TEĎ ZABEZPEČENO)
# ---
@login_required
def detail_ukolu(request, pk):
    """
    Zobrazí detail jednoho úkolu, POUZE pokud je k němu uživatel přiřazen.
    Zpracuje i přidání komentáře.
    """
    
    # 1. BEZPEČNOST: Najdeme uživatele, nebo 404
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    
    

    ukol = get_object_or_404(Ukol, pk=pk)
    
    # 3. BEZPEČNOST: Ověříme, že uživatel je členem projektu tohoto úkolu
    try:
        # Pokusíme se najít projekt úkolu v seznamu projektů uživatele
        aktualni_uzivatel.projekty.get(pk=ukol.projekt.pk)
    except Projekt.DoesNotExist:
        # Pokud se to nepovede (user není člen), vyhodíme chybu 404
        raise Http404("Nemáte oprávnění k zobrazení tohoto úkolu.")
    
    formular = KomentarForm()

    if request.method == 'POST':
        formular = KomentarForm(request.POST) 
        if formular.is_valid():
            novy_komentar = formular.save(commit=False)
            novy_komentar.ukol = ukol
            novy_komentar.autor = aktualni_uzivatel # Teď už ho máme bezpečně
            novy_komentar.save()

            Aktivita.objects.create(
                typ=Aktivita.TYP_KOMENTAR,
                autor=aktualni_uzivatel, # Musíš mít 'aktualni_uzivatel'
                projekt=ukol.projekt,      # Musíš mít 'ukol'
                text_obsah=truncatewords(novy_komentar.text, 10), # Použij truncatewords z minula
                popis_odkazu=f"Úkol: {ukol.nazev}",
                url_odkaz=reverse('detail_ukolu', args=[ukol.id])
            )

            return redirect('detail_ukolu', pk=ukol.pk)

    # Načtení dat pro zobrazení
    prirazeni_lidi = PrirazeniUkolu.objects.filter(ukol=ukol).select_related('uzivatel', 'role_ukol')
    komentare = Komentar.objects.filter(ukol=ukol).select_related('autor').order_by('-datum_vytvoreni')
    
    context = {
        'ukol': ukol,
        'prirazeni_lidi': prirazeni_lidi,
        'komentare': komentare,
        'formular_komentare': formular, 
        'uzivatel': aktualni_uzivatel,
    }
    
    return render(request, 'taskmanager/detail_ukolu.html', context)


# ---
# Stránka 4: Nový úkol (TEĎ ZABEZPEČENO)
# ---
@login_required
def novy_ukol(request, projekt_id):
    """
    Zobrazí formulář pro nový úkol, POUZE pokud má uživatel
    přístup k danému projektu.
    """
    # 1. BEZPEČNOST: Najdeme uživatele
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    
    # 2. BEZPEČNOST: Ověříme, že uživatel má přístup k projektu
    projekt = get_object_or_404(
        Projekt.objects.filter(prirazeni_uzivatele=aktualni_uzivatel),
        pk=projekt_id
    )

    if request.method == 'POST':
        formular = NovyUkolForm(request.POST)
        if formular.is_valid():
            novy_ukol = formular.save(commit=False)
            novy_ukol.projekt = projekt 
            novy_ukol.autor = aktualni_uzivatel
            
            try:
                default_stav = StavUkolu.objects.get(nazev_stavu='Nový')
                novy_ukol.stav = default_stav
                novy_ukol.save()
                formular.save_m2m()  # Uložíme i M:N pole (štítky)

                Aktivita.objects.create(
                    typ=Aktivita.TYP_VYTVORENI,
                    autor=aktualni_uzivatel,
                    projekt=projekt,
                    text_obsah=novy_ukol.nazev,
                    popis_odkazu=f"Úkol: {novy_ukol.nazev}",
                    url_odkaz=reverse('detail_ukolu', args=[novy_ukol.id])
                )
                
                default_role = RoleUkol.objects.get(nazev_role='Řešitel')
                PrirazeniUkolu.objects.create(
                    uzivatel=aktualni_uzivatel,
                    ukol=novy_ukol,
                    role_ukol=default_role
                )
                
                return redirect('kanban_nastenka', projekt_id=projekt.id)
                
            except (StavUkolu.DoesNotExist, RoleUkol.DoesNotExist):
                formular.add_error(None, "Chyba konfigurace: Chybí 'Nový' stav nebo 'Řešitel' role v databázi.")
    else:
        formular = NovyUkolForm()

    context = {
        #'formular_ukolu': formular,
        'formular': formular,
        'projekt': projekt
    }
    return render(request, 'taskmanager/novy_ukol.html', context)


# ---
# Stránka 5: Upravit úkol (TEĎ ZABEZPEČENO)
# ---
@login_required
def upravit_ukol(request, pk):
    """
    Zobrazí formulář pro úpravu úkolu, POUZE pokud je k němu uživatel přiřazen.
    """
    # 1. BEZPEČNOST: Najdeme uživatele
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    
    

    ukol = get_object_or_404(Ukol, pk=pk)
    
    # 3. BEZPEČNOST: Ověříme, že uživatel je členem projektu tohoto úkolu
    try:
        aktualni_uzivatel.projekty.get(pk=ukol.projekt.pk)
    except Projekt.DoesNotExist:
        raise Http404("Nemáte oprávnění k úpravě tohoto úkolu.")

    if request.method == 'POST':
        formular = UkolForm(request.POST, instance=ukol)
        if formular.is_valid():
            # Uložíme data z formuláře, ale ještě ne do databáze
            ukol = formular.save(commit=False) 
            
            # --- NAŠE NOVÁ AUTOMATICKÁ LOGIKA ---
            try:
                # Najdeme si stav "Hotovo"
                stav_hotovo = StavUkolu.objects.get(nazev_stavu='Hotovo')
                
                # 1. Pokud uživatel nastavil stav na "Hotovo" A úkol ještě nemá datum dokončení
                if ukol.stav == stav_hotovo and ukol.datum_dokonceni is None:
                    ukol.datum_dokonceni = timezone.now() # Nastavíme aktuální čas
                
                # 2. Pokud uživatel přesunul úkol ZPĚT z "Hotovo" (např. na "V řešení")
                elif ukol.stav != stav_hotovo and ukol.datum_dokonceni is not None:
                    ukol.datum_dokonceni = None # Vymažeme datum dokončení
                    
            except StavUkolu.DoesNotExist:
                # Pokud v adminu chybí stav "Hotovo", nic se nestane
                pass
            # --- KONEC NOVÉ LOGIKY ---
            
            ukol.save() # Teď finálně uložíme úkol i s našimi změnami

            formular.save_m2m()  # Uložíme i M:N pole (štítky)
            
            # Pošleme uživatele zpět na detail úkolu
            return redirect('detail_ukolu', pk=ukol.pk)
    else:
        formular = UkolForm(instance=ukol)

    context = {
        #'formular_ukolu': formular,
        'formular': formular,
        'ukol': ukol
    }
    return render(request, 'taskmanager/upravit_ukol.html', context)


# ---
# Stránka 6: Smazat úkol (TEĎ ZABEZPEČENO)
# ---
@login_required
def smazat_ukol(request, pk):
    """
    Smaže úkol.
    Pravidla:
    1. Manažer může smazat jakýkoliv úkol.
    2. Běžný uživatel může smazat POUZE úkol, který sám vytvořil (jehož je autorem).
    """
    
    # 1. Získáme aktuálního uživatele
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    
    # 2. ZMĚNA ZDE: Najdeme úkol "naslepo", bez kontroly oprávnění.
    # Jen ověříme, že vůbec existuje.
    try:
        ukol = Ukol.objects.get(pk=pk)
    except Ukol.DoesNotExist:
        # Pokud úkol neexistuje VŮBEC (ani pro manažera), pak je 404 správně.
        # Ale my to řešit nemusíme, prostě přesměrujeme pryč.
        messages.error(request, "Požadovaný úkol nebyl nalezen.")
        return redirect('dashboard') # Nebo jiná bezpečná stránka

    # 3. Zkontrolujeme oprávnění (Nová Logika)
    muze_smazat = False
    
    # Pravidlo 1: Je uživatel Manažer?
    if aktualni_uzivatel.role_system.nazev_role == 'Manažer':
        muze_smazat = True
        
    # Pravidlo 2: Není manažer, ale je autorem úkolu?
    elif ukol.autor == aktualni_uzivatel:
        muze_smazat = True
        
    # 4. Zpracování požadavku
    
    if not muze_smazat:
        # !!! TOTO JE TA ZMĚNA, KTEROU CHCEŠ !!!
        # Pokud jsme se dostali sem, uživatel NEMÁ oprávnění.
        # Nevrátíme 404, ale vrátíme ho na detail s chybovou hláškou.
        messages.error(request, "Nemáte oprávnění smazat tento úkol. Mazat může pouze autor úkolu nebo manažer.")
        # Použijeme ID projektu, protože na detail úkolu uživatel možná také nemůže
        return redirect('kanban_nastenka', projekt_id=ukol.projekt.id)

    # Pokud jsme zde, uživatel oprávnění MÁ.
    
    # Zpracujeme pouze POST požadavek (z formuláře)
    if request.method == 'POST':
        id_projektu = ukol.projekt.id # Zapamatujeme si ID projektu
        nazev_ukolu = ukol.nazev     # Zapamatujeme si název pro zprávu

        # ZÁPIS DO DENÍKU AKTIVIT (PŘED SMAZÁNÍM!)
        Aktivita.objects.create(
            typ=Aktivita.TYP_SMAZANI,
            autor=aktualni_uzivatel,
            projekt=ukol.projekt,
            text_obsah=ukol.nazev,
            popis_odkazu=f"Projekt: {ukol.projekt.nazev}", # Nemůžeme odkazovat na úkol
            url_odkaz=None # Úkol bude smazaný
        )
        
        ukol.delete() # Smažeme úkol
        
        messages.success(request, f"Úkol '{nazev_ukolu}' byl úspěšně smazán.")
        return redirect('kanban_nastenka', projekt_id=id_projektu)
    
    # Pokud se sem uživatel dostal metodou GET (např. ručním zadáním URL),
    # prostě ho pošleme zpět na kanban.
    return redirect('kanban_nastenka', projekt_id=ukol.projekt.id)


# ---
# Utility: Odhlášení (Tato už byla bezpečná)
# ---
def vlastni_logout(request):
    """
    Jednoduchá funkce, která odhlásí uživatele
    a přesměruje ho na hlavní stránku (seznam projektů).
    """
    logout(request)
    return redirect('seznam_projektu')




@login_required      # Musí být přihlášený
@manager_required    # A musí být Manažer
def novy_projekt(request):
    """
    Zobrazí formulář pro nový projekt (jen pro Manažery)
    a zpracuje jeho odeslání.
    """
    
    if request.method == 'POST':
        formular = ProjektForm(request.POST)
        if formular.is_valid():
            # 1. Uložíme projekt
            novy_projekt = formular.save() 

            try:
                # 2. Automaticky přiřadíme tvůrce jako "Hlavního řešitele"
                aktualni_uzivatel = Uzivatel.objects.get(email=request.user.email)
                # (Musíš mít v adminu vytvořenou RoleProjekt "Hlavní řešitel")
                default_role = RoleProjekt.objects.get(nazev_role='Hlavní řešitel')

                PrirazeniProjektu.objects.create(
                    uzivatel=aktualni_uzivatel,
                    projekt=novy_projekt,
                    role_projekt=default_role
                )
                
                # 3. Pošleme ho rovnou na Kanban nového projektu
                return redirect('kanban_nastenka', projekt_id=novy_projekt.id)

            except (Uzivatel.DoesNotExist, RoleProjekt.DoesNotExist):
                # Chyba v nastavení admina
                formular.add_error(None, "Chyba konfigurace: Uživatel nebo role 'Hlavní řešitel' nebyla nalezena.")
    else:
        # (GET) Uživatel se jen dívá, ukážeme prázdný formulář
        formular = ProjektForm()

    context = {
        'formular_projektu': formular
        #'formular': formular
    }
    #return render(request, 'taskmanager/novy_projekt.html', context)
    return render(request, 'taskmanager/novy_projekt.html', {'formular': formular})




def register_view(request):
    """
    Zobrazí formulář pro registraci a zpracuje ji.
    Vytvoří DVA uživatelské objekty:
    1. Django `User` (pro auth)
    2. Náš `Uzivatel` (pro aplikační logiku)
    """
    if request.user.is_authenticated:
        # Pokud je uživatel přihlášený, nemá tu co dělat
        return redirect('seznam_projektu')

    if request.method == 'POST':
        formular = RegistrationForm(request.POST)
        if formular.is_valid():
            email = formular.cleaned_data.get('email')
            jmeno = formular.cleaned_data.get('jmeno')
            prijmeni = formular.cleaned_data.get('prijmeni')
            password = formular.cleaned_data.get('password')

            try:
                # Najdeme výchozí role (musí existovat v adminu!)
                default_role = RoleSystem.objects.get(nazev_role='Uživatel')
                # Zkusíme najít "Programátor", pokud ne, vezmeme jakoukoliv
                default_pozice = Pozice.objects.filter(nazev_pozice='Programátor').first()
                if not default_pozice:
                    default_pozice = Pozice.objects.first() # Vezme jakoukoliv

            except (RoleSystem.DoesNotExist, Pozice.DoesNotExist) as e:
                # Toto je chyba konfigurace, pokud admin nenastavil číselníky
                formular.add_error(None, f"Chyba registrace: Základní role ('Uživatel' nebo 'Pozice') nebyly nalezeny v databázi. {e}")
                return render(request, 'taskmanager/register.html', {'formular': formular})

            # 1. Vytvoříme Django Auth Usera (ten drží heslo)
            # Username bude stejný jako email
            user = User.objects.create_user(
                username=email, 
                email=email, 
                password=password
            )
            user.first_name = jmeno
            user.last_name = prijmeni
            user.save()

            # 2. Vytvoříme našeho aplikačního Uzivatele
            Uzivatel.objects.create(
                email=email,
                jmeno=jmeno,
                prijmeni=prijmeni,
                heslo_hash='djangopassword', # Placeholder, přihlašování řeší Django
                role_system=default_role,
                pozice=default_pozice
            )
            
            # 3. Rovnou ho přihlásíme
            login(request, user)
            
            # 4. Pošleme ho na hlavní stránku
            return redirect('seznam_projektu')
            
    else:
        # (GET) Uživatel se jen dívá, ukážeme prázdný formulář
        formular = RegistrationForm()

    context = {
        #'form': formular
        'formular': formular
    }
    return render(request, 'taskmanager/register.html', context)




@login_required
@manager_required  # <-- Zámek jen pro Manažery
def upravit_projekt(request, projekt_id):
    """
    Zobrazí formulář pro úpravu existujícího projektu.
    Přístupné pouze pro uživatele s rolí "Manažer".
    """
    # 1. Najdeme projekt, který chceme upravit
    # Ověření přístupu dělá dekorátor, zde už nemusíme řešit
    projekt = get_object_or_404(Projekt, pk=projekt_id)

    if request.method == 'POST':
        # 2. Uživatel odeslal data, vytvoříme formulář s nimi
        formular = ProjektForm(request.POST, instance=projekt)
        
        if formular.is_valid():
            formular.save() # Uloží změny
            
            # Pošleme uživatele zpět na Kanban nástěnku
            return redirect('kanban_nastenka', projekt_id=projekt.id)
    
    else:
        # 3. Uživatel se jen dívá (GET)
        #    Vytvoříme formulář a PŘEDVYPLNÍME ho daty
        formular = ProjektForm(instance=projekt)

    # Zobrazíme stránku s (předvyplněným) formulářem
    context = {
        #'formular_projektu': formular,
        'formular': formular,
        'projekt': projekt
    }
    return render(request, 'taskmanager/upravit_projekt.html', context)
    




@login_required
# @manager_required  <-- TENTO ŘÁDEK JSME SMAZALI
def priradit_uzivatele_k_projektu(request, projekt_id):
    """
    ZOBRAZÍ seznam členů všem členům projektu.
    POUZE Manažerům umožní členy přidávat, odebírat a měnit jim role.
    """
    
    # 1. BEZPEČNOST: Najdeme uživatele, nebo 404
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)

    projekt = get_object_or_404(
        Projekt.objects.filter(prirazeni_uzivatele=aktualni_uzivatel),
        pk=projekt_id
    )
    
    # 2. BEZPEČNOST: Najdeme projekt, POUZE pokud je uživatel jeho členem
    projekt = get_object_or_404(
        Projekt.objects.filter(prirazeni_uzivatele=aktualni_uzivatel), 
        pk=projekt_id
    )

    # Zpracování formulářů POUZE POKUD JE UŽIVATEL MANAŽER
    if aktualni_uzivatel.role_system.nazev_role == 'Manažer' and request.method == 'POST':
        
        # --- AKCE 1: ODEBRÁNÍ ČLENA ---
        if 'odebrat_prirazeni_id' in request.POST:
            odebrat_id = request.POST.get('odebrat_prirazeni_id')
            try:
                prirazeni = PrirazeniProjektu.objects.get(pk=odebrat_id, projekt=projekt)
                prirazeni.delete()
                return redirect('priradit_uzivatele_k_projektu', projekt_id=projekt.id)
            except PrirazeniProjektu.DoesNotExist:
                pass 

        # --- AKCE 2: ZMĚNA ROLE ČLENA ---
        elif 'zmenit_roli_prirazeni_id' in request.POST:
            zmenit_id = request.POST.get('zmenit_roli_prirazeni_id')
            nova_role_id = request.POST.get('nova_role_id')
            try:
                prirazeni = PrirazeniProjektu.objects.get(pk=zmenit_id, projekt=projekt)
                nova_role = RoleProjekt.objects.get(pk=nova_role_id)
                prirazeni.role_projekt = nova_role
                prirazeni.save()
                return redirect('priradit_uzivatele_k_projektu', projekt_id=projekt.id)
            except (PrirazeniProjektu.DoesNotExist, RoleProjekt.DoesNotExist):
                pass

        # --- AKCE 3: PŘIDÁNÍ NOVÉHO ČLENA ---
        else:
            formular = PrirazeniProjektuForm(request.POST, projekt=projekt)
            if formular.is_valid():
                prirazeni = formular.save(commit=False)
                prirazeni.projekt = projekt
                prirazeni.save()
                return redirect('priradit_uzivatele_k_projektu', projekt_id=projekt.id)
    
    # (GET) Zobrazíme prázdný formulář (pro manažery)
    formular = PrirazeniProjektuForm(projekt=projekt)

    # --- Data pro zobrazení (pro všechny) ---
    clenove = PrirazeniProjektu.objects.filter(projekt=projekt).select_related('uzivatel', 'role_projekt')
    vsechny_role_projektu = RoleProjekt.objects.all()

    context = {
        'projekt': projekt,
        'formular': formular,
        'clenove': clenove,
        'vsechny_role_projektu': vsechny_role_projektu,
        'uzivatel': aktualni_uzivatel, # <-- PŘIDALI JSME UŽIVATELE
    }
    return render(request, 'taskmanager/priradit_uzivatele.html', context)




@login_required
def moje_ukoly(request):
    """
    Zobrazí jednoduchý seznam všech úkolů přiřazených 
    aktuálnímu uživateli napříč všemi projekty.
    Zobrazí jen úkoly, které NEJSOU hotové.
    """
    
    # 1. Najdeme našeho uživatele
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    
    # 2. Najdeme všechny jeho úkoly, které NEJSOU ve stavu "Hotovo"
    #    a seřadíme je podle termínu (ty bez termínu dáme na konec)
    prirazene_ukoly = Ukol.objects.filter(
        prirazeni_uzivatele=aktualni_uzivatel
    ).exclude(
        stav__nazev_stavu='Hotovo'
    ).select_related(
        'projekt', 'stav', 'priorita'
    ).order_by(
        models.F('termin').asc(nulls_last=True), 'priorita__nazev_priority'
    )
    
    # POZNÁMKA: Pro řazení podle .F('termin') je potřeba naimportovat:
    # from django.db import models
    # Přidej to úplně nahoru do views.py, pokud to tam nemáš

    context = {
        #'prirazene_ukoly': prirazene_ukoly,
        'ukoly': prirazene_ukoly,
        'uzivatel': aktualni_uzivatel,
    }
    return render(request, 'taskmanager/moje_ukoly.html', context)




@login_required
@manager_required  # <-- Zámek jen pro Manažery
def smazat_projekt(request, projekt_id):
    """
    Trvale smaže celý projekt, včetně všech jeho úkolů.
    Přístupné pouze pro uživatele s rolí "Manažer".
    """
    # 1. Najdeme projekt, který chceme smazat
    projekt = get_object_or_404(Projekt, pk=projekt_id)
    
    # 2. Z bezpečnostních důvodů mažeme pouze pokud je to POST
    if request.method == 'POST':
        projekt.delete()
        # Po smazání pošleme manažera na hlavní seznam projektů
        return redirect('seznam_projektu')
    
    # 3. Pokud se sem někdo dostal omylem (GET),
    #    pošleme ho zpět na stránku pro úpravy
    return redirect('upravit_projekt', projekt_id=projekt.id)




@login_required
@manager_required  # <-- Zámek jen pro Manažery
def priradit_uzivatele_k_ukolu(request, pk):
    """
    Umožní Manažerům PŘIŘAZOVAT, ODEBÍRAT a MĚNIT ROLE
    uživatelů v rámci jednoho úkolu.
    """
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    ukol = get_object_or_404(Ukol, pk=pk)
    
    # Bezpečnostní kontrola: Ověříme, že manažer je členem projektu, 
    # do kterého tento úkol patří
    projekt = get_object_or_404(
        Projekt.objects.filter(prirazeni_uzivatele=aktualni_uzivatel), 
        pk=ukol.projekt.id
    )

    if request.method == 'POST':
        
        # --- AKCE 1: ODEBRÁNÍ ČLENA ---
        if 'odebrat_prirazeni_id' in request.POST:
            odebrat_id = request.POST.get('odebrat_prirazeni_id')
            try:
                prirazeni = PrirazeniUkolu.objects.get(pk=odebrat_id, ukol=ukol)
                prirazeni.delete()
                return redirect('priradit_uzivatele_k_ukolu', pk=ukol.pk)
            except PrirazeniUkolu.DoesNotExist:
                pass 

        # --- AKCE 2: ZMĚNA ROLE ČLENA ---
        elif 'zmenit_roli_prirazeni_id' in request.POST:
            zmenit_id = request.POST.get('zmenit_roli_prirazeni_id')
            nova_role_id = request.POST.get('nova_role_id')
            try:
                prirazeni = PrirazeniUkolu.objects.get(pk=zmenit_id, ukol=ukol)
                nova_role = RoleUkol.objects.get(pk=nova_role_id)
                prirazeni.role_ukol = nova_role
                prirazeni.save()
                return redirect('priradit_uzivatele_k_ukolu', pk=ukol.pk)
            except (PrirazeniUkolu.DoesNotExist, RoleUkol.DoesNotExist):
                pass

        # --- AKCE 3: PŘIDÁNÍ NOVÉHO ČLENA ---
        else:
            formular = PrirazeniUkoluForm(request.POST, ukol=ukol)
            if formular.is_valid():
                prirazeni = formular.save(commit=False)
                prirazeni.ukol = ukol
                prirazeni.save()
                return redirect('priradit_uzivatele_k_ukolu', pk=ukol.pk)
    
    else:
        # (GET) Zobrazíme prázdný formulář pro přidání
        formular = PrirazeniUkoluForm(ukol=ukol)

    # --- Data pro zobrazení ---
    clenove = PrirazeniUkolu.objects.filter(ukol=ukol).select_related('uzivatel', 'role_ukol')
    vsechny_role_ukolu = RoleUkol.objects.all()

    context = {
        'ukol': ukol,
        'formular': formular,
        'clenove': clenove,
        'vsechny_role_ukolu': vsechny_role_ukolu,
        'uzivatel': aktualni_uzivatel, # Pro podmínky v HTML
    }
    return render(request, 'taskmanager/priradit_uzivatele_ukolu.html', context)




@login_required
def smazat_komentar(request, komentar_id):
    """
    Smaže jeden konkrétní komentář.
    Povoleno pouze pokud je uživatel autorem komentáře
    NEBO pokud je Manažer.
    """
    
    # 1. Najdeme přihlášeného uživatele a komentář
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    komentar = get_object_or_404(Komentar, pk=komentar_id)
    
    # Zapamatujeme si ID úkolu, abychom věděli, kam se vrátit
    id_ukolu = komentar.ukol.id

    # 2. Ověření oprávnění
    uzivatel_je_autor = (komentar.autor == aktualni_uzivatel)
    uzivatel_je_manager = (aktualni_uzivatel.role_system.nazev_role == 'Manažer')

    # 3. Z bezpečnostních důvodů mažeme pouze pokud je to POST
    if request.method == 'POST':
        # 4. Smažeme, jen pokud má oprávnění
        if uzivatel_je_autor or uzivatel_je_manager:
            komentar.delete()
            # Vrátíme uživatele zpět na detail úkolu
            return redirect('detail_ukolu', pk=id_ukolu)
    
    # 5. Pokud to byl GET požadavek nebo uživatel neměl oprávnění,
    #    prostě ho vrátíme zpět na detail úkolu
    return redirect('detail_ukolu', pk=id_ukolu)




@login_required
def dashboard_view(request):
    """
    Zobrazí hlavní Dashboard s přehledem všeho.
    """
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)

    # --- Widget 1: Moje úkoly (beze změny) ---
    moje_ukoly = Ukol.objects.filter(
        prirazeni_uzivatele=aktualni_uzivatel
    ).exclude(
        stav__nazev_stavu='Hotovo'
    ).order_by(
        F('termin').asc(nulls_last=True)
    )

    # --- Widget 2: Moje projekty (beze změny) ---
    moje_projekty = aktualni_uzivatel.projekty.order_by('-datum_vytvoreni')

    # --- Widget 3: NOVÁ LOGIKA - Čteme jen deník aktivit ---
    
    # Vezmeme všechny aktivity z projektů, kde je uživatel členem
    posledni_aktivity = Aktivita.objects.filter(
        projekt__prirazeni_uzivatele=aktualni_uzivatel
    ).select_related(
        'autor', 'projekt'
    ).order_by('-datum') # Řazení už máme v modelu, ale jistota
    
    # Omezení na X položek už řešíme pomocí 'max-height' a 'overflow-auto' v HTML,
    # takže pošleme všechny.

    context = {
        'moje_ukoly': moje_ukoly,
        'moje_projekty': moje_projekty,
        'seznam_aktivit': posledni_aktivity, # Posíláme nový seznam
        'uzivatel': aktualni_uzivatel,
    }
    
    return render(request, 'taskmanager/dashboard.html', context)




@login_required
def calendar_view(request):
    """
    Zobrazí stránku s kalendářem (ta se pak sama naplní daty).
    """
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    context = {
        'uzivatel': aktualni_uzivatel,
    }
    return render(request, 'taskmanager/kalendar.html', context)




@login_required
def calendar_data(request):
    """
    Toto je naše API. Vrací data ve formátu JSON,
    která si JavaScriptový kalendář přečte.
    """
    aktualni_uzivatel = get_object_or_404(Uzivatel, email=request.user.email)
    
    # Připravíme si prázdný seznam událostí
    events = []
    
    # 1. Barva pro ÚKOLY (Modrá)
    barva_ukolu = "#0d6efd"
    
    # Najdeme všechny úkoly s termínem, které jsou v projektech uživatele
    ukoly = Ukol.objects.filter(
        projekt__prirazeni_uzivatele=aktualni_uzivatel,
        termin__isnull=False # Důležité: jen ty, co mají termín
    ).distinct()
    
    for ukol in ukoly:
        events.append({
            'title': f"Úkol: {ukol.nazev}",
            'start': ukol.termin.strftime("%Y-%m-%d"),
            'url': f"/ukol/{ukol.id}/", # Odkaz na detail úkolu
            'color': barva_ukolu,
            'allDay': True # Termíny jsou na celý den
        })
        
    # 2. Barva pro PROJEKTY (Červená)
    barva_projektu = "#dc3545"
    
    # Najdeme všechny projekty s termínem, kde je uživatel členem
    projekty = aktualni_uzivatel.projekty.filter(
        termin__isnull=False # Důležité: jen ty, co mají termín
    )
    
    for projekt in projekty:
        events.append({
            'title': f"PROJEKT: {projekt.nazev}",
            'start': projekt.termin.strftime("%Y-%m-%d"),
            'url': f"/projekt/{projekt.id}/kanban/", # Odkaz na Kanban
            'color': barva_projektu,
            'allDay': True
        })

    # Vrátíme seznam událostí jako JSON
    return JsonResponse(events, safe=False)