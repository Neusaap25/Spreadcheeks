# Cijfermannetje

Telegram-bot die inkoop, verkoop en kosten in een Google Sheet zet.

## Gebruik (in Telegram)

| Je typt | Wat er gebeurt |
|---|---|
| `gekocht iPhone 13 Pro Max 128GB alleen batterij 225` | nieuwe rij op het blad Telefoons; de bot stelt de onderdelenprijs voor uit eerdere rijen |
| `verkocht iPhone 14 voor 250` | zoekt het toestel op voorraad, vult verkoopdatum en -prijs in; bij meerdere treffers vraagt hij welke |
| `50 euro getankt` | nieuwe regel op het blad Kosten (categorie Benzine) |
| `/overzicht` | winst, voorraad en saldo, rechtstreeks uit het blad Overzicht |
| `/maand` | verkocht en winst deze en vorige maand |
| `/voorraad` | wat er nu op voorraad staat |
| `/kosten` | totaal, deze maand, per persoon en de laatste regels van het blad Kosten |
| `/laatste` | de laatste vijf toestellen in de sheet |
| `/ongedaan` | laat zien wat je laatste invoer was en haalt die na een "ja" weg |
| `/annuleer` | stopt waar je mee bezig bent |

Begrijpt de bot een zin niet (bijvoorbeeld 'die 13 pro is gisteren weg voor 480'), dan vraagt hij het LLM-vangnet (Gemini) om de zin te lezen.
Ook dan schrijft de bot pas na jouw `ja`. Datums: standaard vandaag; `gisteren`, `15-12` en `15 december` werken ook.
Kolom Wie (Q) laat zien wie een inkoop heeft genoteerd.

## Hoe het werkt

- `cijfermannetje.py` haalt nieuwe berichten op, begrijpt ze met vaste regels (geen externe AI-dienst)
  en schrijft via een Google-service-account in de sheet.
- Alleen chats in `TOEGESTANE_CHATS` worden bediend (formaat `123:Anna,456:Piet`).
- Gesprekken en de leespositie van Telegram staan in het blad **Botstatus** (niet wijzigen).
- Draait het niet, dan blijven berichten bij Telegram wachten en komen ze bij de volgende run aan de beurt.

## Instellingen

In `.env` (lokaal, staat in `.gitignore`) of als GitHub-secret:
`TELEGRAM_BOT_TOKEN`, `SHEET_ID`, `TOEGESTANE_CHATS`, `GEMINI_API_KEY` (optioneel, voor het vangnet) en `GOOGLE_SLEUTEL_JSON` (de inhoud van `sleutel.json`;
lokaal volstaat het bestand `sleutel.json` naast het script).

## Opdrachten

```
python cijfermannetje.py                      # verwerk nieuwe berichten
python cijfermannetje.py --proef "tekst" ...  # uitproberen, schrijft niets
python cijfermannetje.py --chatnummers        # wie heeft de bot een bericht gestuurd
python cijfermannetje.py --instellen          # bladen Kosten en Botstatus aanmaken (eenmalig, gedaan)
python -m unittest discover -s tests          # tests
```

## Iemand toevoegen

1. De ander stuurt de bot een bericht. Een onbekende krijgt zijn chatnummer terug.
2. Zet `nummer:Naam` erbij in `TOEGESTANE_CHATS` (lokaal in `.env`, en in het GitHub-secret).

## Beperkingen

- Nieuwe rijen komen op de eerste vrije plek onder de laatste ingevulde rij van het blad Telefoons.
  De sheet heeft 1000 rijen; daarna moet je zelf rijen toevoegen.
- Een gesprek dat een dag stil ligt, vervalt.

## LLM-vangnet (Gemini)

- Alleen gebruikt als de vaste regels geen werkwoord (gekocht, verkocht, kosten) herkennen. Zonder `GEMINI_API_KEY` staat het uit.
- Kostenbescherming: maximaal 20 aanroepen per dag (`LLM_MAX_PER_DAG`), berichten worden afgekapt op 300 tekens, alleen toegestane chats.
- Wat naar Google gaat: de tekst van het bericht en de lijst met modellen. Geen namen, geen sheet, geen chat-ID's.
- Elke uitkomst wordt gecontroleerd (modelnaam, bedragen, datum) en gaat daarna nog door de bevestigingsstap.
- Valt het LLM weg (tegoed op, storing), dan werkt de bot gewoon zonder.

## Snelheid

- cron-job.org start de workflow elke 2 minuten (08:00-23:00). Je eerste bericht wordt dus binnen ongeveer 2 minuten beantwoord.
- Na een bericht blijft de run nog 3 minuten luisteren (maximaal 8 minuten per run). Vervolgvragen van een gesprek krijgen daardoor direct antwoord. Bij stilte stopt de run vanzelf.
- Twee runs tegelijk kunnen niet: de workflow zet ze in een wachtrij, zodat een bericht nooit dubbel wordt verwerkt.
- `python cijfermannetje.py --eenmalig` luistert niet door (handig bij testen).

## Menu in Telegram

`python cijfermannetje.py --menu` zet de opdrachtenlijst die Telegram toont bij het typen van een schuine streep (eenmalig; blijft bewaard).
