# 📚 Lembrete de Prazos Acadêmicos (Google Calendar → Discord)

## 1. Sobre o Projeto e Problema Resolvido
Escreva aqui a sua dor real (ex.: "perdia prazos de entrega por não olhar o calendário
todo dia"). A automação lê o Google Calendar e avisa no Discord, todo dia, quais
provas e entregas estão chegando, com cor de urgência, sem precisar abrir nada.

## 2. Arquitetura e Fluxo de Funcionamento
```
[Agendamento diário (schedule, 08:00)]
        ↓
[Python baixa o .ics do Google Calendar (iCal secreto)]
        ↓
[Processamento: filtra próximos X dias + palavras-chave → calcula dias restantes → classifica urgência]
        ↓
[Webhook Discord: embed colorido (🔴 hoje/amanhã · 🟡 até 3 dias · 🟢 até 7 dias) + log]
```

## 3. Tecnologias e APIs Utilizadas
- Python 3
- `requests` (HTTP), `icalendar` (leitura do .ics), `schedule` (agendamento), `python-dotenv` (variáveis de ambiente)
- Google Calendar (feed iCal) e Webhook do Discord
- Formatos: iCal (entrada) e JSON (payload de saída)

## 4. Pré-requisitos e Como Executar
1. **Link do calendário:** Google Calendar (web) → Configurações do calendário → *Integrar agenda* → copiar o **Endereço secreto no formato iCal**.
2. **Webhook:** Discord → Editar canal → Integrações → Webhooks → Novo webhook → Copiar URL.
3. Rodar:
```bash
git clone <url-do-seu-repositorio>
cd lembrete-prazos
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # edite com seus dois links
python main.py --once       # uma verificação imediata
python main.py              # fica rodando e avisa todo dia no horário definido
```
⚠️ O link iCal é secreto: quem tiver ele lê seu calendário. Nunca suba o `.env` para o GitHub.

## 5. Demonstração (Resultados)
_Adicione aqui prints do aviso no Discord e do `lembrete.log`._

## 6. Melhorias Futuras (Roadmap)
- Não repetir avisos já enviados
- Resumo semanal toda segunda-feira
- Suporte a eventos recorrentes e à API oficial do Google Calendar (OAuth)
