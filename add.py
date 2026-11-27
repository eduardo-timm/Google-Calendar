import os
import sys
from datetime import datetime

import requests
from dotenv import load_dotenv
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

load_dotenv()
WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
CALENDAR_ID = os.getenv("CALENDAR_ID", "primary")
PALAVRAS_CHAVE = [p.strip().lower() for p in os.getenv("PALAVRAS_CHAVE", "").split(",") if p.strip()]
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def autenticar():
    """Login OAuth: abre o navegador só na 1ª vez; depois reutiliza o token.json."""
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None  # token vencido/revogado: refaz o login

    if not creds or not creds.valid:
        if not os.path.exists("credentials.json"):
            sys.exit("ERRO: arquivo credentials.json não encontrado (veja o README).")
        fluxo = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = fluxo.run_local_server(port=0)

    with open("token.json", "w") as f:
        f.write(creds.to_json())
    return creds


def formatar_inicio(inicio):
    """Converte o início devolvido pela API em texto legível."""
    if "dateTime" in inicio:
        return datetime.fromisoformat(inicio["dateTime"]).strftime("%d/%m/%Y às %H:%M")
    return datetime.fromisoformat(inicio["date"]).strftime("%d/%m/%Y (dia todo)")


def criar_evento(texto):
    """Envia o texto livre ao Google, que interpreta título, data e hora."""
    servico = build("calendar", "v3", credentials=autenticar())
    try:
        return servico.events().quickAdd(calendarId=CALENDAR_ID, text=texto).execute()
    except HttpError as e:
        sys.exit(f"ERRO da API do Google (HTTP {e.resp.status}). Verifique CALENDAR_ID e permissões.")
    except OSError as e:
        sys.exit(f"ERRO de rede ao falar com o Google: {e}")


def avisar_discord(titulo, quando):
    """Confirma o cadastro no Discord (opcional: só envia se o webhook estiver configurado)."""
    if not WEBHOOK_URL:
        return
    payload = {"username": "Lembrete Acadêmico", "content": f"✅ Prazo cadastrado: **{titulo}** — {quando}"}
    try:
        resp = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        if resp.status_code not in (200, 204):
            print(f"Aviso: Discord respondeu HTTP {resp.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"Aviso: falha ao enviar para o Discord: {e}")


if __name__ == "__main__":
    texto = " ".join(sys.argv[1:]).strip() or input("Prazo (ex.: Prova de Redes 05/12 14h): ").strip()
    if not texto:
        sys.exit("Nenhum texto informado.")

    if PALAVRAS_CHAVE and not any(p in texto.lower() for p in PALAVRAS_CHAVE):
        print(f"Atenção: o título não tem nenhuma palavra-chave ({', '.join(PALAVRAS_CHAVE)}); "
              "o lembrete diário vai ignorar este evento.")

    evento = criar_evento(texto)
    titulo = evento.get("summary", texto)
    quando = formatar_inicio(evento["start"])

    print(f"Evento criado: {titulo} — {quando}")
    print(f"Link: {evento.get('htmlLink')}")
    avisar_discord(titulo, quando)
