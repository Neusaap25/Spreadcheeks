import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cijfermannetje as c  # noqa: E402

SERIES = ["iPhone 6", "iPhone 8", "iPhone 8 Plus", "iPhone X", "iPhone XS", "iPhone XS Max", "iPhone 11",
          "iPhone 11 Pro", "iPhone 11 Pro Max", "iPhone 13", "iPhone 13 mini", "iPhone 13 Pro", "iPhone 13 Pro Max",
          "iPhone 14", "iPhone 14 Pro", "iPhone 16e", "Combinatie / onderdelen", "PlayStation 5"]
VANDAAG = dt.date(2026, 12, 21)


def rij(datum, model, serie, soort, gebrek, inkoop, ond="", verkocht=""):
    r = [""] * 17
    r[0] = c.serienummer(datum) if datum else ""
    r[2], r[3], r[4], r[5], r[6], r[7], r[9] = model, serie, soort, gebrek, inkoop, ond, verkocht
    return r


def rijen():
    kop = ["Inkoopdatum"] + [""] * 16
    return [kop,
            rij(dt.date(2026, 1, 5), "IPhone 13 pro max", "iPhone 13 Pro Max", "Alleen batterij", "Batterij", 220, 16.89),
            rij(dt.date(2026, 2, 5), "IPhone 13 pro max", "iPhone 13 Pro Max", "Alleen batterij", "Batterij", 230, 13.97),
            rij(dt.date(2026, 3, 5), "IPhone 14 pro", "iPhone 14 Pro", "Geen gebreken", "Geen gebreken", 400, "", 480),
            rij(dt.date(2026, 4, 5), "IPhone 14 pro 128 GB", "iPhone 14 Pro", "Geen gebreken", "Geen gebreken", 410),
            rij(dt.date(2026, 5, 5), "IPhone 14 pro 256 GB", "iPhone 14 Pro", "Geen gebreken", "Geen gebreken", 430),
            rij(dt.date(2026, 6, 5), "IPhone 14", "iPhone 14", "Alleen scherm", "Scherm", 200, 40)]


def ctx(**extra):
    d = {"vandaag": VANDAAG, "series": SERIES, "rijen": rijen(), "wie": "Anna"}
    d.update(extra)
    return d


def gesprek(*berichten, cx=None):
    cx = cx or ctx()
    conv, antwoorden, actie = None, [], None
    for b in berichten:
        antw, conv, actie = c.verwerk(b, conv, cx)
        antwoorden.append(antw)
    return antwoorden, conv, actie


class Herkennen(unittest.TestCase):
    def test_langste_serie_wint(self):
        self.assertEqual(c.vind_serie("iphone 13 pro max 128gb", SERIES)[0], "iPhone 13 Pro Max")
        self.assertEqual(c.vind_serie("iphone 13 pro", SERIES)[0], "iPhone 13 Pro")
        self.assertEqual(c.vind_serie("iphone 13", SERIES)[0], "iPhone 13")
        self.assertEqual(c.vind_serie("iphone xs max", SERIES)[0], "iPhone XS Max")
        self.assertEqual(c.vind_serie("iphone 16e", SERIES)[0], "iPhone 16e")

    def test_iphone_woord_mag_ontbreken_bij_toevoeging(self):
        self.assertEqual(c.vind_serie("een 13 pro max gekocht", SERIES)[0], "iPhone 13 Pro Max")
        self.assertIsNone(c.vind_serie("gekocht voor 13 euro", SERIES)[0])
        self.assertEqual(c.vind_serie("ps5 gekocht", SERIES)[0], "PlayStation 5")

    def test_bedragen(self):
        self.assertEqual(c.bedragen("1.250,50 euro"), [(1250.5, True)])
        self.assertEqual(c.bedragen("13.97"), [(13.97, False)])
        self.assertEqual(c.bedragen("€225,-"), [(225.0, True)])
        self.assertEqual(c.bedrag_uit("225 en 30")[1], True)
        self.assertEqual(c.bedrag_uit("225 en €30"), (30.0, False))

    def test_datums(self):
        self.assertEqual(c.vind_datum("gisteren gekocht", VANDAAG)[0], dt.date(2026, 12, 20))
        self.assertEqual(c.vind_datum("op 15-12", VANDAAG)[0], dt.date(2026, 12, 15))
        self.assertEqual(c.vind_datum("15 december", VANDAAG)[0], dt.date(2026, 12, 15))
        self.assertEqual(c.vind_datum("op 30-12", VANDAAG)[0], dt.date(2025, 12, 30))
        self.assertEqual(c.vind_datum("1-2-2026", VANDAAG)[0], dt.date(2026, 2, 1))
        self.assertIsNone(c.vind_datum("225 euro", VANDAAG)[0])

    def test_soort(self):
        self.assertEqual(c.bepaal_soort(*c.herken_gebreken("alleen batterij")), ("Alleen batterij", "Batterij"))
        self.assertEqual(c.bepaal_soort(*c.herken_gebreken("scherm en achterkant kapot"))[0], "Meerdere reparaties")
        self.assertEqual(c.bepaal_soort(*c.herken_gebreken("camera kapot")), ("Overig gebrek", "Camera"))
        self.assertEqual(c.bepaal_soort(*c.herken_gebreken("geen gebreken"))[0], "Geen gebreken")

    def test_serienummer_rondrit(self):
        self.assertEqual(c.van_serienummer(c.serienummer(VANDAAG)), VANDAAG)
        self.assertEqual(c.serienummer(dt.date(2025, 1, 16)), 45673)


class Inkoop(unittest.TestCase):
    def test_alles_in_een_bericht_zonder_gebreken(self):
        antw, conv, actie = gesprek("gekocht iPhone 13 Pro 128GB zwart geen gebreken 450")
        self.assertIn("Inkoop noteren?", antw[0])
        self.assertIn("iPhone 13 Pro 128 GB zwart", antw[0])
        self.assertIn("€ 450,00", antw[0])
        antw, conv, actie = gesprek("gekocht iPhone 13 Pro 128GB zwart geen gebreken 450", "ja")
        self.assertEqual(actie["type"], "inkoop")
        self.assertEqual(actie["serie"], "iPhone 13 Pro")
        self.assertEqual(actie["model"], "iPhone 13 Pro 128 GB zwart")
        self.assertEqual(actie["soort"], "Geen gebreken")
        self.assertEqual(actie["prijs"], 450.0)
        self.assertEqual(actie["datum"], "2026-12-21")
        self.assertEqual(actie["onderdelen"], 0.0)
        self.assertIsNone(conv)

    def test_onderdelenprijs_uit_historie(self):
        antw, conv, _ = gesprek("gekocht iphone 13 pro max alleen batterij 225")
        self.assertIn("€ 13,97", antw[0])           # laatste keer
        self.assertIn("2x eerder", antw[0])
        self.assertIn("€ 16,89", antw[0])           # hoogste
        antw, conv, actie = gesprek("gekocht iphone 13 pro max alleen batterij 225", "ja", "ja")
        self.assertEqual(actie["onderdelen"], 13.97)

    def test_andere_onderdelenprijs_of_geen(self):
        _, _, actie = gesprek("gekocht iphone 13 pro max alleen batterij 225", "12,50", "ja")
        self.assertEqual(actie["onderdelen"], 12.5)
        _, _, actie = gesprek("gekocht iphone 13 pro max alleen batterij 225", "geen", "ja")
        self.assertEqual(actie["onderdelen"], 0.0)

    def test_onderdelen_in_hetzelfde_bericht(self):
        antw, _, _ = gesprek("gekocht iphone 13 pro max alleen batterij 225 onderdelen 15")
        self.assertIn("Inkoop noteren?", antw[0])
        self.assertIn("€ 225,00", antw[0])
        self.assertIn("Onderdelen: € 15,00", antw[0])

    def test_indicatie_van_andere_modellen(self):
        antw, _, _ = gesprek("gekocht iphone 14 pro alleen scherm 300")   # scherm alleen bij iPhone 14 bekend
        self.assertIn("gemiddeld", antw[0])
        self.assertIn("€ 40,00", antw[0])

    def test_vraagt_door(self):
        antw, conv, _ = gesprek("gekocht iphone 13 pro max")
        self.assertIn("gebreken", antw[0])
        antw, conv, _ = gesprek("gekocht iphone 13 pro max", "scherm en batterij")
        self.assertIn("inkoopprijs", antw[1])
        antw, conv, _ = gesprek("gekocht iphone 13 pro max", "scherm en batterij", "310")
        self.assertIn("onderdelen", antw[2])
        antw, conv, _ = gesprek("gekocht iphone 13 pro max", "scherm en batterij", "310", "40")
        self.assertEqual(antw[3].splitlines()[0], "Inkoop noteren?")
        self.assertIn("Meerdere reparaties (Batterij, scherm)", antw[3])

    def test_geen_model(self):
        antw, conv, _ = gesprek("gekocht alleen batterij 225")
        self.assertIn("Welk model", antw[0])
        antw, conv, _ = gesprek("gekocht alleen batterij 225", "13 pro max")
        self.assertIn("Onderdelen", antw[1])

    def test_onbekend_model_blijft_vragen(self):
        antw, conv, _ = gesprek("gekocht alleen batterij 225", "samsung")
        self.assertIn("ken ik niet", antw[1])
        self.assertEqual(conv["wacht"], "serie")

    def test_nee_stopt(self):
        antw, conv, actie = gesprek("gekocht iphone 14 geen gebreken 250", "nee")
        self.assertIsNone(conv)
        self.assertIsNone(actie)

    def test_datum_gisteren(self):
        _, _, actie = gesprek("gisteren gekocht iphone 14 geen gebreken 250", "ja")
        self.assertEqual(actie["datum"], "2026-12-20")

    def test_onduidelijke_bedragen_vragen_door(self):
        antw, conv, _ = gesprek("gekocht iphone 14 geen gebreken 250 of 260")
        self.assertIn("welke is de inkoopprijs", antw[0])


class Verkoop(unittest.TestCase):
    def test_een_kandidaat(self):
        antw, conv, _ = gesprek("verkocht iphone 14 voor 250")
        self.assertIn("Verkoop noteren?", antw[0])
        self.assertIn("Winst: € 10,00", antw[0])    # 250 - (200 + 40)
        antw, conv, actie = gesprek("verkocht iphone 14 voor 250", "ja")
        self.assertEqual(actie, {"type": "verkoop", "rij": 7, "datum": "2026-12-21", "prijs": 250.0})

    def test_meerdere_kandidaten_kiezen(self):
        antw, conv, _ = gesprek("verkocht iphone 14 pro voor 500")
        self.assertIn("Welke bedoel je", antw[0])
        self.assertIn("1.", antw[0])
        self.assertIn("2.", antw[0])
        antw, conv, actie = gesprek("verkocht iphone 14 pro voor 500", "2", "ja")
        self.assertEqual(actie["rij"], 6)    # de 256 GB

    def test_opslag_verkleint_keuze(self):
        antw, conv, _ = gesprek("verkocht iphone 14 pro 128gb voor 500")
        self.assertIn("Verkoop noteren?", antw[0])
        self.assertIn("128 GB", antw[0])

    def test_niet_op_voorraad(self):
        antw, conv, _ = gesprek("verkocht iphone 11 voor 300")
        self.assertIn("geen iPhone 11 op voorraad", antw[0])
        self.assertEqual(conv["wacht"], "serie")

    def test_prijs_ontbreekt(self):
        antw, conv, actie = gesprek("verkocht iphone 14", "250", "ja")
        self.assertIn("hoeveel", antw[0].lower())
        self.assertEqual(actie["prijs"], 250.0)

    def test_ongeldige_keuze(self):
        antw, _, _ = gesprek("verkocht iphone 14 pro voor 500", "9")
        self.assertIn("nummer", antw[1])


class Kosten(unittest.TestCase):
    def test_benzine(self):
        antw, conv, _ = gesprek("50 euro getankt")
        self.assertIn("Kosten noteren?", antw[0])
        self.assertIn("Categorie: Benzine", antw[0])
        self.assertIn("€ 50,00", antw[0])
        _, _, actie = gesprek("50 euro getankt", "ja")
        self.assertEqual(actie["type"], "kosten")
        self.assertEqual(actie["categorie"], "Benzine")
        self.assertEqual(actie["prijs"], 50.0)
        self.assertEqual(actie["wie"], "Anna")

    def test_omschrijving_blijft_kort(self):
        antw, _, _ = gesprek("ik was vandaag 35 euro kwijt aan postnl")
        self.assertIn("Categorie: Verzending", antw[0])
        self.assertIn("Omschrijving: Postnl", antw[0])
        antw, _, _ = gesprek("vandaag bij de pompen 50 euro aan benzine betaald omdat de tank leeg was en ik moest rijden")
        self.assertIn("Omschrijving: Benzine", antw[0])      # te lang: valt terug op de categorie

    def test_kale_opslag_is_geen_prijs(self):
        antw, _, _ = gesprek("heb een 14 pro max 256 opgehaald met kapotte achterkant voor 380")
        self.assertNotIn("meerdere bedragen", antw[0])
        self.assertEqual(c.bedrag_uit("256 380"), (380.0, False))
        self.assertEqual(c.bedrag_uit("128"), (128.0, False))          # enig bedrag blijft gewoon een bedrag
        self.assertEqual(c.bedrag_uit("256 euro en 380"), (256.0, False))

    def test_vraagt_categorie(self):
        antw, conv, _ = gesprek("kosten 12,50")
        self.assertIn("Welke categorie", antw[0])
        antw, conv, actie = gesprek("kosten 12,50", "verzending", "ja")
        self.assertEqual(actie["categorie"], "Verzending")

    def test_vraagt_bedrag(self):
        antw, _, _ = gesprek("getankt")
        self.assertIn("Hoeveel", antw[0])


class Overig(unittest.TestCase):
    def test_los_bedrag_vraagt_soort(self):
        antw, conv, _ = gesprek("225")
        self.assertIn("inkoop", antw[0])
        antw, conv, _ = gesprek("iphone 14 225", "inkoop")
        self.assertIn("gebreken", antw[1])

    def test_onzin(self):
        antw, conv, _ = gesprek("hallo hoe gaat het")
        self.assertIn("/hulp", antw[0])
        self.assertIsNone(conv)

    def test_nieuwe_invoer_vervangt_oude(self):
        antw, conv, _ = gesprek("gekocht iphone 14", "verkocht iphone 14 voor 250")
        self.assertIn("laat ik vallen", antw[1])
        self.assertEqual(conv["soort"], "verkoop")

    def test_verwijderen_wordt_ongedaan_en_sluit_open_vraag(self):
        for zin in ("haal het laatste toestel eruit de 14 pro 200 euro met batterij", "verwijder de laatste",
                    "kun je dat weghalen", "haal die er maar weer uit weg", "ongedaan maken"):
            _, conv, actie = gesprek("gekocht iphone 14", zin)       # er stond al een vraag open
            self.assertEqual(actie, {"type": "ongedaan"}, zin)
            self.assertIsNone(conv, zin)                  # de openstaande vraag vervalt

    def test_opgehaald_blijft_een_inkoop(self):
        antw, conv, actie = gesprek("opgehaald iphone 14 geen gebreken 250")
        self.assertIn("Inkoop noteren?", antw[0])

    def test_commandos(self):
        self.assertIn("Voorbeelden", gesprek("/start")[0][0])
        self.assertIn("Er stond niets open", gesprek("/annuleer")[0][0])
        self.assertEqual(gesprek("/ongedaan")[2], {"type": "ongedaan"})
        self.assertIn("iPhone 14 Pro: 2", gesprek("/voorraad")[0][0])

    def test_voorraad_en_vrije_rij(self):
        self.assertEqual([nr for nr, _ in c.voorraad(rijen())], [2, 3, 5, 6, 7])
        self.assertEqual(c.eerste_vrije_rij(rijen()), 8)

    def test_geld_opmaak(self):
        self.assertEqual(c.eur(1234.5), "€ 1.234,50")
        self.assertEqual(c.eur(0), "€ 0,00")

    def test_toegestane_chats(self):
        import os
        os.environ["TOEGESTANE_CHATS"] = "123:Anna, 456:Piet"
        self.assertEqual(c.toegestane_chats(), {"123": "Anna", "456": "Piet"})


class Vangnet(unittest.TestCase):
    def test_uitkomst_wordt_gecontroleerd(self):
        k = c.llm_naar_gevonden
        self.assertIsNone(k({"soort": "onbekend"}, ctx()))
        self.assertIsNone(k("onzin", ctx()))
        self.assertIsNone(k({"soort": "wissen"}, ctx()))
        u = k({"soort": "verkoop", "serie": "iPhone 99", "prijs": -5, "datum": "2099-01-01", "categorie": "Alcohol",
               "gebreken": ["Hologram"], "extra": "x" * 50}, ctx())
        self.assertEqual(u, {"intent": "verkoop"})     # alles ongeldige is genegeerd
        u = k({"soort": "inkoop", "serie": "iPhone 13 Pro", "prijs": 450, "datum": "2026-12-20",
               "gebreken": ["Batterij"], "extra": "128 GB zwart"}, ctx())
        self.assertEqual(u["serie"], "iPhone 13 Pro")
        self.assertEqual(u["soort"], "Alleen batterij")
        self.assertEqual(u["prijs"], 450.0)
        self.assertEqual(u["datum"], "2026-12-20")

    def test_vangnet_gaat_nog_steeds_via_bevestiging(self):
        def nep(tekst):
            return c.llm_naar_gevonden({"soort": "verkoop", "serie": "iPhone 14", "prijs": 250}, ctx())
        antw, conv, actie = gesprek("die 14 is weg voor 250", cx=ctx(llm=nep))
        self.assertIn("Verkoop noteren?", antw[0])
        self.assertIsNone(actie)                       # nog niets geschreven
        antw, conv, actie = gesprek("die 14 is weg voor 250", "ja", cx=ctx(llm=nep))
        self.assertEqual(actie["type"], "verkoop")

    def test_zonder_vangnet_of_bij_falen_blijft_het_oude_gedrag(self):
        antw, _, _ = gesprek("hallo hoe gaat het", cx=ctx(llm=lambda t: None))
        self.assertIn("/hulp", antw[0])

    def test_werkwoord_herkend_dan_geen_llm_nodig(self):
        aangeroepen = []
        gesprek("gekocht iphone 14 geen gebreken 250", cx=ctx(llm=lambda t: aangeroepen.append(t)))
        self.assertEqual(aangeroepen, [])

    def test_dagmaximum(self):
        import os
        os.environ["GEMINI_API_KEY"] = "test"
        orig = c.llm_lees
        n = []
        c.llm_lees = lambda t, cx: n.append(1)
        try:
            status = {}
            for _ in range(c.LLM_MAX_PER_DAG + 5):
                c.llm_beperkt(status, "tekst", ctx())
            self.assertEqual(len(n), c.LLM_MAX_PER_DAG)
            c.llm_beperkt(status, "tekst", ctx(vandaag=VANDAAG + dt.timedelta(days=1)))   # nieuwe dag, teller reset
            self.assertEqual(len(n), c.LLM_MAX_PER_DAG + 1)
        finally:
            c.llm_lees = orig
            del os.environ["GEMINI_API_KEY"]

    def test_geen_sleutel_geen_aanroep(self):
        import os
        os.environ.pop("GEMINI_API_KEY", None)
        self.assertIsNone(c.llm_beperkt({}, "tekst", ctx()))
        self.assertIsNone(c.llm_lees("tekst", ctx()))


GRID = [
    [], ["", "Telefoons — overzicht"], ["", "Alles rekent automatisch mee"], [],
    ["", "Gerealiseerde winst", "", "", "Rendement op inkoop", "", "", "Op voorraad"],
    ["", "€ 8.822", "", "", "41%", "", "", "26"], [],
    ["", "Verkoop", "", "", "Voorraad", "", "", "Maand", "Verkocht", "Winst"],
    ["", "Aantal verkocht", "102", "", "Aantal op voorraad", "26", "", "jul 2025", "-", "-"],
    ["", "Omzet", "€ 30.432", "", "Geïnvesteerd in voorraad", "€ 4.292", "", "aug 2025", "9", "€ 852"],
    ["", "Kosten verkochte toestellen", "€ 21.610", "", "Langer dan 90 dagen", "11", "", "sep 2025", "24", "€ 1.832"],
    ["", "Gerealiseerde winst", "€ 8.822", "", "Waarde daarvan", "€ 1.237", "", "nov 2026", "2", "€ 348"],
    ["", "Gemiddelde winst per toestel", "€ 86", "", "", "", "", "dec 2026", "6", "€ 467"],
    ["", "Gemiddelde marge", "29%", "", "", "", "", "okt 2026", "-", "-"],
    ["", "Gem. dagen tot verkoop", "150"], [],
    ["", "Resultaat", "", "", "Crediet"],
    ["", "Gerealiseerde winst", "€ 8.822", "", "Crediet Piet", "€ 1.385,00"],
    ["", "Overige kosten (fotoshoot)", "€ 100", "", "Crediet Anna", "-€ 280,00"],
    ["", "Winst na overige kosten", "€ 8.722"],
    ["", "Kasresultaat (na voorraadinkoop)", "€ 4.430"],
]


class Overzichten(unittest.TestCase):
    def test_overzicht(self):
        t = c.overzicht_tekst(GRID)
        self.assertIn("102 toestellen, omzet € 30.432", t)
        self.assertIn("Winst € 8.822 (gemiddeld € 86 per toestel, marge 29%)", t)
        self.assertIn("Rendement op inkoop 41%", t)
        self.assertIn("26 toestellen, € 4.292 geïnvesteerd", t)
        self.assertIn("11 al langer dan 90 dagen (€ 1.237)", t)
        self.assertIn("Winst na overige kosten € 8.722", t)
        self.assertIn("Kasresultaat (na voorraadinkoop) € 4.430", t)
        self.assertIn("Crediet Piet: € 1.385,00", t)
        self.assertIn("Crediet Anna: -€ 280,00", t)
        self.assertNotIn("Crediet:", t)           # de kopregel zelf telt niet als saldo

    def test_ontbrekende_labels_geven_geen_foutmelding(self):
        self.assertIn("kan het blad Overzicht niet lezen", c.overzicht_tekst([[""], ["iets anders"]]))

    def test_maand(self):
        t = c.maand_tekst(GRID, VANDAAG)
        self.assertIn("dec 2026: 6 verkocht, winst € 467", t)
        self.assertIn("nov 2026: 2 verkocht, winst € 348", t)
        t = c.maand_tekst(GRID, dt.date(2026, 10, 3))
        self.assertIn("okt 2026: nog niets verkocht", t)

    def test_kosten(self):
        rijen_ = [["Datum", "Wie", "Omschrijving", "Categorie", "Bedrag"],
                  [c.serienummer(dt.date(2026, 11, 3)), "Anna", "Verzenden", "Verzending", 7.5],
                  [c.serienummer(dt.date(2026, 12, 20)), "Piet", "Getankt", "Benzine", 50]]
        t = c.kosten_tekst(rijen_, VANDAAG)
        self.assertIn("totaal € 57,50, deze maand € 50,00", t)
        self.assertIn("• Piet: € 50,00", t)
        self.assertIn("20-12 · Benzine · € 50,00 · Piet", t)
        self.assertIn("nog geen kosten", c.kosten_tekst(rijen_[:1], VANDAAG))

    def test_laatste(self):
        t = c.laatste_tekst(rijen())
        self.assertIn("IPhone 14 · inkoop € 200,00 · op voorraad", t)
        self.assertIn("verkocht voor € 480,00", t)
        self.assertEqual(t.splitlines()[1].split(" · ")[1], "IPhone 14")      # nieuwste bovenaan

    def test_opdrachten_geven_info_actie(self):
        for cmd, wat in (("/overzicht", "overzicht"), ("/maand", "maand"), ("/kosten", "kosten"), ("/laatste", "laatste"),
                         ("overzicht", "overzicht")):
            self.assertEqual(gesprek(cmd)[2], {"type": "info", "wat": wat}, cmd)

    def test_kosten_opdracht_is_geen_nieuwe_kostenpost(self):
        self.assertIsNone(gesprek("/kosten")[1])           # geen openstaand gesprek

    def test_menu_en_hulp(self):
        self.assertTrue(all(c_ == c_.lower() and len(d) <= 256 for c_, d in c.MENU))
        for opdracht in ("overzicht", "maand", "voorraad", "kosten", "laatste"):
            self.assertIn("/" + opdracht, c.HULP)


class Luisteren(unittest.TestCase):
    """De luisterlus van draai(): blijft na een bericht luisteren en stopt bij stilte, nooit eindeloos."""

    def opzet(self, antwoorden):
        klok = {"t": 0.0}
        aanroepen = []

        class NepTijd:
            @staticmethod
            def monotonic():
                return klok["t"]

        class NepSheet:
            def status_laden(self):
                return {"offset": 0}

            def lijsten(self):
                return SERIES

        def nep_telegram(methode, **velden):
            aanroepen.append(velden.get("timeout"))
            klok["t"] += velden.get("timeout") or 0       # een lange poll kost echt tijd
            return antwoorden(len(aanroepen))

        self.orig = (c.time, c.Sheet, c.telegram, c.verwerk_updates, c.toegestane_chats)
        c.time, c.Sheet, c.telegram = NepTijd, NepSheet, nep_telegram
        c.verwerk_updates = lambda updates, *a: len(updates)
        c.toegestane_chats = lambda: {"1": "Anna"}
        return aanroepen

    def tearDown(self):
        c.time, c.Sheet, c.telegram, c.verwerk_updates, c.toegestane_chats = self.orig

    def test_zonder_berichten_stopt_hij_meteen(self):
        aanroepen = self.opzet(lambda n: [])
        c.draai()
        self.assertEqual(aanroepen, [0])

    def test_na_een_bericht_blijft_hij_luisteren_en_stopt_bij_stilte(self):
        aanroepen = self.opzet(lambda n: [{"update_id": 1}] if n == 1 else [])
        c.draai()
        self.assertEqual(aanroepen[0], 0)
        self.assertTrue(all(w == c.LUISTER_SECONDEN for w in aanroepen[1:]))
        totaal = sum(w or 0 for w in aanroepen)
        self.assertGreater(totaal, c.STIL_NA_SECONDEN)
        self.assertLess(totaal, c.STIL_NA_SECONDEN + 2 * c.LUISTER_SECONDEN)

    def test_nieuw_bericht_verlengt_het_luisteren(self):
        aanroepen = self.opzet(lambda n: [{"update_id": n}] if n in (1, 5) else [])
        c.draai()
        self.assertGreater(len(aanroepen), 5 + c.STIL_NA_SECONDEN // c.LUISTER_SECONDEN - 1)

    def test_nooit_langer_dan_het_maximum(self):
        aanroepen = self.opzet(lambda n: [{"update_id": n}])        # er komt altijd een bericht
        c.draai()
        totaal = sum(w or 0 for w in aanroepen)
        self.assertLessEqual(totaal, c.MAX_RUN_SECONDEN + c.LUISTER_SECONDEN)

    def test_eenmalig_blijft_niet_hangen(self):
        aanroepen = self.opzet(lambda n: [{"update_id": 1}])
        c.draai(blijf=False)
        self.assertEqual(aanroepen, [0])


if __name__ == "__main__":
    unittest.main()
