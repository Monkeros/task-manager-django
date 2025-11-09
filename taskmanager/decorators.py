# v souboru taskmanager/decorators.py

from functools import wraps
from django.shortcuts import redirect
from .models import Uzivatel

def role_required(role_name):
    """
    Tento dekorátor ověří, jestli má přihlášený uživatel
    (spárovaný přes email) požadovanou systémovou roli.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            try:
                # Najdeme našeho Uzivatele podle přihlášeného Django usera
                uzivatel = Uzivatel.objects.get(email=request.user.email)
                
                # ZKONTROLUJEME ROLI
                if uzivatel.role_system.nazev_role == role_name:
                    # Role sedí, pustíme ho dál
                    return view_func(request, *args, **kwargs)
                else:
                    # Nemá oprávnění, vrátíme ho na seznam projektů
                    return redirect('seznam_projektu')
            except Uzivatel.DoesNotExist:
                # Není spárovaný, vrátíme ho pryč
                return redirect('seznam_projektu')
        return _wrapped_view
    return decorator

# Vytvoříme specifický zámek jen pro Manažery
manager_required = role_required('Manažer')