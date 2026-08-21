"""
Autenticazione della web app — login a sessione Django.

Le credenziali sono quelle del superuser creato da `manage.py create_admin`
(lo stesso utente che entra in /admin/): non esiste un'anagrafica separata per
il gestionale, così cambiare la password dal pannello admin la cambia anche
per l'accesso alla web app.
"""
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def _dati_utente(user):
    return {
        'username': user.username,
        'nome_completo': user.get_full_name() or user.username,
        'is_superuser': user.is_superuser,
    }


@api_view(['GET'])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def me(request):
    """
    Stato della sessione corrente.

    Il frontend lo chiama all'avvio per sapere se mostrare la schermata di
    accesso o il gestionale: risponde sempre 200, anche da anonimo, così un
    utente non autenticato non genera errori in console (ed è per questo che
    l'healthcheck di Nginx punta qui e non su /api/dashboard/).

    `ensure_csrf_cookie` fa arrivare il cookie csrftoken al browser prima
    ancora del login: senza, le chiamate di scrittura successive verrebbero
    respinte da SessionAuthentication per token CSRF mancante.
    """
    if request.user.is_authenticated:
        return Response({'authenticated': True, 'user': _dati_utente(request.user)})
    return Response({'authenticated': False, 'user': None})


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """Verifica le credenziali e apre la sessione (cookie sessionid)."""
    username = (request.data.get('username') or '').strip()
    password = request.data.get('password') or ''

    if not username or not password:
        return Response(
            {'detail': 'Inserisci username e password.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # authenticate() rifiuta da sé gli utenti disattivati (is_active=False).
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response(
            {'detail': 'Username o password non corretti.'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    login(request, user)
    return Response({'authenticated': True, 'user': _dati_utente(user)})


@api_view(['POST'])
@permission_classes([AllowAny])
def logout_view(request):
    """
    Chiude la sessione. È AllowAny di proposito: uscire quando la sessione è
    già scaduta deve riportare al login, non restituire un errore.
    """
    logout(request)
    return Response({'authenticated': False, 'user': None})
