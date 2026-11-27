import logging
import os
import sys
import time
from datetime import datetime

import requests
import schedule
from dotenv import load_dotenv
from icalendar import Calendar

load_dotenv()
WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
ICAL_URL = os.getenv("GOOGLE_CALENDAR_ICAL_URL")
DIAS_AVISO = int(os.getenv("DIAS_AVISO", "7"))
HORARIO_ENVIO = os.getenv("HORARIO_ENVIO", "08:00")
PALAVRAS_CHAVE = [p.strip().lower() for p in os.getenv("PALAVRAS_CHAVE", "").split(",") if p.strip()]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("lembrete.log"), logging.StreamHandler()],
)


def baixar_calendario():
    """Baixa o arquivo .ics do Google Calendar. Retorna None se falhar."""
    try:
        resp = requests.get(ICAL_URL, timeout=15)
    except requests.exceptions.RequestException as e:
        logging.error("Falha de rede ao acessar o Google Calendar: %s", e)
        return None

    if resp.status_code != 200:
        logging.error("Google Calendar respondeu HTTP %s", resp.status_code)
        return None
    return resp.content


def extrair_prazos(conteudo_ics, hoje):
    """Lê o calendário, filtra eventos dos próximos DIAS_AVISO dias e calcula os dias restantes."""
    try:
        calendario = Calendar.from_ical(conteudo_ics)
    except ValueError as e:
        logging.error("Calendário inválido: %s", e)
        return []

    prazos = []
    for evento in calendario.walk("VEVENT"):
        if evento.get("dtstart") is None:
            continue

        titulo = str(evento.get("summary", "Sem título"))
        inicio = evento.get("dtstart").dt

        # Evento pode ser "dia todo" (date) ou ter horário (datetime)
        if isinstance(inicio, datetime):
            if inicio.tzinfo:
                inicio = inicio.astimezone()  # converte para o fuso local
            data_evento, hora = inicio.date(), inicio.strftime("%H:%M")
        else:
            data_evento, hora = inicio, "dia todo"

        dias = (data_evento - hoje).days

        # Filtros: só prazos futuros dentro da janela e que contenham as palavras-chave
        if dias < 0 or dias > DIAS_AVISO:
            continue
        if PALAVRAS_CHAVE and not any(p in titulo.lower() for p in PALAVRAS_CHAVE):
            continue

        prazos.append({"titulo": titulo, "data": data_evento, "hora": hora, "dias": dias})

    return sorted(prazos, key=lambda p: p["dias"])


def classificar(dias):
    """Define emoji e texto conforme a urgência."""
    if dias == 0:
        return "🔴", "HOJE"
    if dias == 1:
        return "🔴", "AMANHÃ"
    if dias <= 3:
        return "🟡", f"em {dias} dias"
    return "🟢", f"em {dias} dias"


def montar_payload(prazos):
    """Monta o JSON (embed) que será enviado ao Discord."""
    mais_urgente = prazos[0]["dias"]
    cor = 0xE74C3C if mais_urgente <= 1 else 0xF1C40F if mais_urgente <= 3 else 0x2ECC71

    campos = []
    for p in prazos[:25]:  # limite de campos do Discord
        emoji, quando = classificar(p["dias"])
        campos.append({
            "name": f"{emoji} {p['titulo']}",
            "value": f"{p['data'].strftime('%d/%m/%Y')} às {p['hora']} — **{quando}**",
            "inline": False,
        })

    return {
        "username": "Lembrete Acadêmico",
        "embeds": [{
            "title": f"📚 {len(prazos)} prazo(s) nos próximos {DIAS_AVISO} dias",
            "color": cor,
            "fields": campos,
            "footer": {"text": datetime.now().strftime("Enviado em %d/%m/%Y %H:%M")},
        }],
    }


def enviar_discord(payload):
    """Envia o aviso ao webhook, tratando erros de rede e de status."""
    try:
        resp = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        if resp.status_code in (200, 204):
            logging.info("Aviso enviado ao Discord.")
        else:
            logging.error("Discord respondeu HTTP %s: %s", resp.status_code, resp.text)
    except requests.exceptions.RequestException as e:
        logging.error("Falha ao enviar para o Discord: %s", e)


def rodar_verificacao():
    """Tarefa principal: baixa o calendário, processa e avisa se houver prazos."""
    conteudo = baixar_calendario()
    if conteudo is None:
        return

    prazos = extrair_prazos(conteudo, datetime.now().date())
    logging.info("%d prazo(s) encontrado(s).", len(prazos))

    if prazos:
        enviar_discord(montar_payload(prazos))
    else:
        logging.info("Nenhum prazo próximo, nada a enviar.")


if __name__ == "__main__":
    if not WEBHOOK_URL or not ICAL_URL:
        sys.exit("ERRO: defina DISCORD_WEBHOOK_URL e GOOGLE_CALENDAR_ICAL_URL no arquivo .env")

    rodar_verificacao()  # roda já na partida (útil para a demo ao vivo)
    if "--once" in sys.argv:
        sys.exit(0)

    schedule.every().day.at(HORARIO_ENVIO).do(rodar_verificacao)  # gatilho: agendamento diário
    logging.info("Lembrete ativo. Verificação diária às %s.", HORARIO_ENVIO)
    while True:
        schedule.run_pending()
        time.sleep(30)
