# Starý telefon jako most k topení – návod

Starý Samsung (S21 nebo S23) leží u topení na nabíječce a drží s ním Bluetooth.
Hlavní telefon ho ovládá odkudkoli přes Tailscale. Nic se nekupuje, všechny aplikace jsou zdarma.

```
topení ◄─Bluetooth─► starý telefon: Chrome (stránka „most“) + Termux (server.py)
                                    ▲
                                    │ Tailscale (šifrované, odkudkoli)
                                    ▼
                           hlavní telefon: Chrome
```

Automatika (termostat a cyklus) běží **na starém telefonu**. Hlavní telefon jen mění
nastavení a posílá povely, takže ho klidně můžeš zavřít.

---

## 1. Starý telefon: aplikace

1. **Termux** z F-Droidu: otevři `f-droid.org`, stáhni F-Droid a v něm najdi Termux.
   (Verze z Google Play je zastaralá, tu nepoužívej.)
2. **Tailscale** z Google Play. Přihlas se stejným účtem jako na hlavním telefonu.
3. **Chrome** tam už nejspíš máš.
## 2. Starý telefon: spuštění serveru v Termuxu

Otevři Termux a napiš (jen poprvé):

```
pkg update -y && pkg install -y python
termux-setup-storage
```

U `termux-setup-storage` povol přístup k souborům.

Stáhni aplikaci z GitHubu (jen poprvé, dál stačí tlačítko „Aktualizovat aplikaci“):

```
mkdir -p ~/sunster && cd ~/sunster
curl -fLO https://raw.githubusercontent.com/fikefak-svg/Sunster-topeni/main/index.html
curl -fLO https://raw.githubusercontent.com/fikefak-svg/Sunster-topeni/main/server.py
```

Pak (a stejně tak po každém restartu telefonu):

```
termux-wake-lock
python ~/sunster/server.py --token TVUJKOD
```

Místo `TVUJKOD` si vymysli vlastní heslo. Bez něj by mohl topení ovládat kdokoli ve stejné Wi-Fi.
Termux nech běžet na pozadí, nezavírej ho.

## 3. Starý telefon: stránka „most“

1. **Zavři originální aplikaci Sunster** na obou telefonech. Topení zvládne jen jedno spojení.
2. V Chrome otevři `http://localhost:8080/#most`.
3. Otevři **NASTAVENÍ** a vyplň:
   - PIN: `1234`
   - MAC / Serial Number: ze Settings → Information v původní aplikaci (nebo nech prázdné, vezme se z názvu topení)
   - Přístupový kód mostu: stejný jako `TVUJKOD`
4. Klepni na **Hotovo** a pak na **PŘIPOJIT**. Vyber topení (název začíná `BYD-`).
   Když se Chrome zeptá na „zařízení v okolí“ nebo polohu, povol to.
5. Klepni na **Ztlumit displej**. Obrazovka zčerná a jen malý text se občas posune, aby se displej nevypaloval.

## 4. Starý telefon: aby ho Samsung neuspal

- **Nastavení → Péče o baterii a zařízení → Baterie → Limity využití na pozadí → Nikdy neuspávané aplikace:**
  přidej Termux, Chrome a Tailscale.
- **Nastavení → Baterie → Ochrana baterie** (případně „Další nastavení baterie“): zapni, aby se baterie
  nabíjela jen do 80–85 %. Na nabíječce pořád to baterii hodně šetří.
- **Možnosti pro vývojáře → Nevypínat obrazovku** (Stay awake) – displej při nabíjení nezhasne.
  Možnosti pro vývojáře zapneš tak, že 7× klepneš na Nastavení → O telefonu → Informace o softwaru → Číslo sestavení.
- Stránka mostu sama drží displej rozsvícený, dokud je otevřená v popředí.
- Telefon dej do 5–10 m od topení, Bluetooth dál moc nedosáhne.

## 5. Hlavní telefon

1. Nainstaluj **Tailscale** a přihlas se stejným účtem.
2. V aplikaci Tailscale najdi starý telefon a opiš jeho adresu `100.x.y.z`.
3. V Chrome otevři `http://100.x.y.z:8080/`.
4. V **NASTAVENÍ** vyplň Přístupový kód mostu. Role „Dálkově přes most“ se zvolí sama.
5. V menu Chrome dej **Přidat na plochu**. Pak to máš jako aplikaci.

Teď můžeš točit kolečkem, zapínat a vypínat i nastavit termostat a cyklus. Všechno se pošle mostu.

---

## Další funkce

- **Plán:** karta Plán → *Upravit* → *Přidat čas*. Každý čas má start, délku, režim (teplota nebo stupeň) a dny.
  Na začátku topení zapne, na konci vypne (pokud ho nechce termostat nebo jiná automatika). Když ho během
  plánu vypneš ručně, nechá ho vypnuté. Plán má přednost před termostatem a cyklem. Časů může být víc.
- **Jen aplikace** (Nastavení → Hlídání, zapnuté): topení má vlastní funkci *Auto Start/Stop* – u cíle zhasne
  a pak se samo znovu zapálí. Aplikace ji při připojení v topení vypne. A když se topení zapne a aplikace mu
  to neřekla, upozorní a vypne ho. Pozor: to platí i pro zapnutí ovladačem u topení – pak tuhle volbu vypni.
- **Termostat:** zapne, když teplota klesne pod „Zapnout pod“, a vypne až nad „Vypnout nad“ (třeba 20 → 25 °C).
  *Výkon Auto* = topení dostane cíl „Vypnout nad“ a výkon si řídí samo (daleko od cíle naplno, u cíle ubírá).
  *Výkon 1–10* = topí pořád tímhle stupněm, dokud nedosáhne „Vypnout nad“.
- **Hlídání plamene** (Nastavení → Hlídání): upozorní a vypne, když topení 3 minuty „Topí“ pořád stejným stupněm,
  a přesto těleso spadne o 60 °C a víc pod 120 °C, nebo když se za 20 minut 2× nepovede zapálit.
  Obojí nejspíš znamená, že došla nafta nebo je v palivu vzduch. Ubírání výkonu u cílové teploty ani běžné
  usínání a nové zapálení se nehlásí.
- **Časové okno:** topí jen v nastaveném čase (třeba 22:00–6:00), nebo s „naopak netopit“ v tu dobu netopí.
  Samo o sobě topí celé okno; s termostatem nebo cyklem jen tehdy, když to dovolí i ony.
- **Proti mrazu:** když teplota klesne pod nastavenou hodnotu, topení se zapne i při vypnuté automatice
  a vypne se o 3 °C výš.
- **Napájení** (Nastavení → Hlídání): *Autobaterie* – pod „Vypnout pod“ topení samo vypne, ať auto nastartuje.
  *Zásuvka 230 V* – jen upozorní, když zdroj dává málo.
- **Statistiky:** doba hoření, odhad nafty a peněz dnes, za 7 a 30 dní, od natankování a celkem.
- **Historie** (karta Statistiky → *Historie*): cena nafty (Kč/L), útrata dnes / 7 dní / 30 dní / celkem,
  průměr Kč za den (kalendářní i jen dny, kdy se topilo), Kč za hodinu hoření, přehled po dnech a seznam
  zapnutí (od–do, doba hoření, nafta, Kč, proč se zaplo a vyplo). Vše je odhad, zpřesní ho zápis stavu nádrže.
- **Ikona na ploše:** v Chrome menu ⋮ → *Přidat na plochu*. Na hlavním telefonu se otevře v Chrome
  (adresa přes Tailscale je http, takže to nejde jako úplně samostatná aplikace).

## Kontrola

Ikona štítu vlevo nahoře otevře **Kontrolu**: seznam všeho, co jde ověřit (spojení s mostem,
Bluetooth, čerstvost dat, chyby topení, baterie, těleso, nafta, automatika, upozornění, verze)
se zelenou / oranžovou / červenou značkou a historii posledních chyb a upozornění.
Tečka u ikony ukazuje celkový stav. Tlačítko **Poslat testovací upozornění** ověří ntfy.

## Aktualizace

V **NASTAVENÍ → Aktualizovat aplikaci** (na kterémkoli telefonu) si most stáhne nejnovější
`index.html` a `server.py` z GitHubu, sám se restartuje a obě stránky se obnoví.
Po obnovení může být potřeba na starém telefonu znovu klepnout na PŘIPOJIT.

## 6. Upozornění do mobilu (zdarma, volitelné)

1. Na hlavní telefon nainstaluj aplikaci **ntfy** (Google Play, zdarma, bez registrace).
2. V ntfy dej **+** a přihlas se k odběru tématu s dlouhým nesmyslným názvem, třeba `topeni-k8x3q7zz`.
3. Ve stránce (na kterémkoli telefonu) v **NASTAVENÍ → Upozornění do mobilu přes ntfy** zadej stejné téma.

Most pak pošle upozornění, i když máš stránku zavřenou:
- dochází nafta (varování) a nafta skoro došla (topení se samo vypne),
- chyba topení (E-kód), přehřátí tělesa, slabá baterie, oxid uhelnatý (topení se vypne),
- topení přes 2 minuty neodpovídá, nebo se starý telefon (most) odmlčel.

Kdo zná název tématu, upozornění uvidí taky. Proto ho vymysli dlouhé.

## Nádrž a spotřeba

Topení **neměří hladinu nafty ani příkon**. Posílá jen teplotu v místnosti a tělesa, napětí,
stupeň, stav a chyby (některé desky i CO a nadmořskou výšku). Nafta je proto **odhad**:
po natankování klepni na **Natankováno** a appka odečítá spotřebu podle doby běhu a stupně
(0,16 L/h na stupni 1 až 0,9 L/h na stupni 10, upravíš v Nastavení). Topný výkon je taky jen odhad
(stupeň × 0,8 kW). Odhad se může lišit o desítky procent, tak si hranice nastav s rezervou.

**Ukazatel v %:** občas klepni na stupnici v aplikaci na číslo nebo čárku podle boku nádrže (mezi čísly jsou 2 čárky, 1 čárka ≈ 8 %), nebo napiš % ručně, a klepni **Zapsat stav**.
Aplikace podle toho opraví odhad, a když od posledního zápisu ubylo aspoň 20 % (a hořelo se aspoň půl hodiny),
porovná skutečnou spotřebu se svým odhadem a odhad spotřeby opraví (poprvé úplně, pak průměruje).
Při tankování napiš, na kolik % jsi dolil (prázdné = plná), a klepni **Natankováno**.

## Co když…

- **Na hlavním telefonu svítí „Starý telefon (most) je offline“:** stránka mostu v Chrome
  není otevřená, nebo neběží Termux. Zkontroluj oboje.
- **„Most běží, topení nepřipojené“:** na starém telefonu klepni na PŘIPOJIT.
- **Po restartu starého telefonu:** spusť znovu příkazy z kroku 2 a otevři stránku z kroku 3.
  Pro automatické spuštění Termuxu po restartu existuje doplněk **Termux:Boot** (taky z F-Droidu),
  stránku v Chrome ale musíš otevřít ručně.
- **Po obnovení stránky se topení nepřipojí samo:** Chrome to dovolí jen s experimentálním
  přepínačem. V Chrome otevři `chrome://flags`, najdi „Web Bluetooth new permissions backend“
  a zapni ho. Jinak stačí klepnout na PŘIPOJIT. (Tohle jsem neověřil na skutečném telefonu.)
- **Povely, které most nestihne do minuty** (třeba byl offline), se zahodí. Topení se tak samo nezapne za hodinu.

## Co ještě nikdo nezkoušel

Celé jsem to vyzkoušel se simulovaným topením (most i dálkové ovládání, zapnutí a termostat).
Na skutečném topení a Samsungu to zatím nikdo nezkoušel. Kdyby něco nesedělo, zapni
v Nastavení „Ladicí výpis“ a pošli mi, co tam je.
