import os, re, sys, urllib.request
from html.parser import HTMLParser

URL = "https://testcisia.it/calendario.php?tolc=cents&l=gb&lingua=inglese"
TOPIC = os.environ.get("NTFY_TOPIC", "")
FERME = ("NOT LONGER AVAILABLE", "NO LONGER AVAILABLE", "NOT BOOKABLE",
         "BOOKINGS CLOSED", "CLOSED BOOKINGS")

class Tableau(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lignes, self.ligne, self.case = [], None, None
    def handle_starttag(self, tag, attrs):
        if tag == "tr": self.ligne = []
        elif tag == "td" and self.ligne is not None: self.case = []
    def handle_data(self, data):
        if self.case is not None: self.case.append(data)
    def handle_endtag(self, tag):
        if tag == "td" and self.case is not None:
            self.ligne.append(" ".join("".join(self.case).split()))
            self.case = None
        elif tag == "tr" and self.ligne:
            self.lignes.append(self.ligne)
            self.ligne = None

def disponibles(html):
    p = Tableau()
    p.feed(html)
    # FORMAT, UNIVERSITY, REGION, CITY, DEADLINE, SEATS, STATE, DATE
    lignes = [l for l in p.lignes if len(l) == 8 and l[0].upper().startswith("CENT")]
    if not lignes:
        sys.exit("Tableau introuvable : la page a change ou bloque le bot.")
    return [l for l in lignes if not any(f in l[6].upper() for f in FERME)]

def notifier(texte):
    req = urllib.request.Request("https://ntfy.sh/" + TOPIC, data=texte.encode(),
        headers={"Title": "Place CEnT-S disponible", "Priority": "urgent", "Click": URL})
    urllib.request.urlopen(req, timeout=30)

if __name__ == "__main__":
    if not TOPIC: sys.exit("NTFY_TOPIC manquant")
    if "--test" in sys.argv:
        notifier("Test : les notifications marchent.")
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    libres = disponibles(html)
    print(len(libres), "place(s)")
    if libres:
        notifier("\n".join(f"{l[1]} ({l[0]}) - test {l[7]}, limite {l[4]}, places {l[5]}" for l in libres[:10]))
