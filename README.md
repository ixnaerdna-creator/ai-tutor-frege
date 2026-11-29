> **AKTUÁLNA VERZIA v1.1 (22. 10. 2026):** Použite model `gpt-6-luna`, `OPENAI_REASONING_EFFORT = "medium"` a pravidlá zo súboru `tutor_rules.txt`. Staršie príklady nastavenia Sol/low uvedené ďalej sú historické; prednosť má tento postup a `NAVOD_PEDAGOGIKA_v1_1.md`.

# Verzia s OpenAI API

Táto verzia **používa OpenAI Responses API namiesto Gemini**. Čítačka, lokálne JSON
texty, vyhľadávanie, výklad kliknutého odseku a 20-krokový sokratovský dialóg
sú zachované. Do API sa prenášajú iba relevantné výňatky a kontext spracúvanej
požiadavky, nie celý JSON automaticky. Model nemá pripojené vyhľadávanie na webe.

## Rýchle nasadenie

1. Nahrajte obsah *tohto* priečinka na GitHub (všetky súbory z projektu,
   vrátane `openai_backend.py`, `requirements.txt` a súborov JSON).
2. V Streamlit Community Cloud otvorte existujúcu aplikáciu, prípadne vytvorte
   novú, a nastavte správny repozitár, vetvu `main`/`master` a hlavný súbor `app.py`.
3. V **App settings → Secrets** zadajte (skutočný kľúč nikdy nevkladajte na GitHub):

```toml
OPENAI_API_KEY = "sk-..."
OPENAI_MODEL = "gpt-6.1-sol"
OPENAI_REASONING_EFFORT = "low"
OPENAI_TIMEOUT_MS = 120000
```

Pre lacnejšiu prevádzku môžete vybrať `gpt-6-luna`, pre náročnejšie diskusie
`gpt-6.1-sol` a úsilie `medium` alebo `high`. Model musí byť dostupný
v danom projekte OpenAI API. Predplatné ChatGPT sa za API neúčtuje;
OpenAI API má vlastné fakturovanie podľa spotreby.

Kľúč vytvoríte na https://platform.openai.com/api-keys
Cenník: https://platform.openai.com/pricing

**Pozor na autorské práva k plným textom a prekladom**, ak má byť GitHub
repozitár verejný.

---

# AI tútor Frege – inštalácia

Táto aplikácia je **samostatná**, nie aktualizácia aplikácie pre Wittgensteina.

## 1. Názov hlavného súboru

**`app.py` môže mať rovnaký názov v oboch projektoch.** Podmienkou je, že sa
nachádzajú v rozličných repozitároch alebo priečinkoch. Pre Streamlit odporúčam
samostatný GitHub repozitár **`ai-tutor-frege`** a samostatný web (napr.
`ai-tutor-frege.streamlit.app`, ak je voľný).

## 2. Súbory v novom GitHub repozitári

Nahrajte tieto súbory zo ZIP balíka do koreňového priečinka repozitára:

- `app.py` – stránka, výber ôsmich textov, výklad a 20-krokový dialóg
- `book_reader.py` – čítačka s odsekmi, nadpismi, vyhľadávaním a posuvníkom
- `tutor_core.py` – spracovanie metadát, vyhľadávanie a zdrojové odkazy
- `frege_texty.json` – úplný dodaný pracovný korpus (8 jedinečných textov)
- `requirements.txt` – knižnice

Súbory `app.py`, `book_reader.py`, `tutor_core.py` **patria k sebe**. Staré
`book_reader.py` a `tutor_core.py` z Traktátu tu nepoužívajte – napríklad ten
starý zahadzoval štruktúru Fregeho kapitol a predpokladal Wittgensteinove tézy.

Obsah priečinkov `tests/` a `.streamlit/secrets.toml.example` nie je nutný
na nasadenie; možno si ho ponechať na vlastnú kontrolu. Nedávajte na GitHub
súbor `.streamlit/secrets.toml` obsahujúci skutočný API kľúč.

## 3. Nasadenie

1. Na GitHub vytvorte **nový** repozitár `ai-tutor-frege` a nahrajte súbory.
2. Na `share.streamlit.io` vytvorte novú aplikáciu z tohto repozitára.
3. Branch: `main`; Main file path: **`app.py`**.
4. V nastaveniach novej aplikácie → **Secrets** zadajte napr.:

   ```toml
   OPENAI_API_KEY = "VÁŠ_SÚKROMNÝ_API_KĽÚČ"
   OPENAI_MODEL = "gpt-6.1-sol"
   OPENAI_REASONING_EFFORT = "low"
   ```

   Model môže byť iný, ale musí byť dostupný vo vašom Google projekte.
   **Chybu 429 nevyrieši iba zmena názvu súboru ani tútora**: jednotlivé
   aplikácie s jedným Google Cloud projektom zdieľajú jeho kvóty.
5. Spustite novú stránku; Traktát ostane na pôvodnom odkaze a bez zmeny.

## 4. Používanie

- **Čítačka:** vyberte dielo; zobrazí sa jeho text s pôvodnými nadpismi a
  informáciami o paragrafe/strane. Klik na jednotlivý odsek vyvolá výklad.
  Výklad nespotrebúva žiaden z 20 diskusných krokov.
- **Vyhľadávanie:** zadajte hľadaný výraz alebo `§ 29` do poľa čítačky;
  šípky ↑ ↓ prechádzajú nálezy a zvýrazňuje sa iba aktuálny nález.
- **Sokratovský dialóg:** rozsah možno nastaviť na jedno vybrané dielo alebo
  na všetky Fregeho texty. Konverzácia je nezávislá od kliknutých výkladov.
- **Export:** celý prepis je možné stiahnuť vo formáte TXT.
- **Názvy a interné ID:** technické ID typu `F08-0241` slúžia na výber odseku.
  Nie sú súčasťou Fregeho pôvodného číslovania. Pri *Základoch aritmetiky*
  sa môže použiť pôvodný paragraf `§` a číslo tlačenej strany podľa JSON.

## 5. Akademická výhrada – kvalita zdrojov

V `frege_texty.json` je 1 364 záznamov: 1 293 záznamov typu `paragraph`,
35 nadpisov a 36 poznámok. Skenovaná česká zbierka a slovenské *Základy
aritmetiky* obsahujú **automaticky rozpoznaný text OCR**, ktorý nie je
filologicky korigovaný. Môžu sa vyskytovať pomýlené znaky, vzorce,
rozdelené alebo nesprávne spojené odseky a chyby v číslovaní. Preto výklad
vychádzajúci z týchto dát **nemožno považovať za bezchybné kritické vydanie**.

Ani obmedzenie API na lokálne úryvky nedokáže technicky zaručiť, že model
nikdy nevyužije predtrénované poznatky. Odkazy a interpretácie treba pri
akademickej práci overovať v PDF. Aplikácia nepoužíva webové vyhľadávanie.

## 6. Overenie

- Sedem unit testov `tests/test_core.py` úspešne prešlo.
- Samostatne bol v prehliadači Chromium testovaný posuvník na 661 skutočných
  záznamoch ôsmeho diela, prechod na koniec a na začiatok, šípky a kliknutie.
- **Skutočné OpenAI API ani nasadená verejná stránka neboli testované**,
  pretože nie je k dispozícii váš API kľúč ani váš bežiaci projekt.

## 7. Lokálny štart

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Vytvorte privátny `.streamlit/secrets.toml` podľa vzoru (nepublikovať).


## Pedagogické pravidlá v1.1 (GPT-6 Luna / medium)

Spoločné pedagogické pravidlá pre výklad a dialóg sú v `tutor_rules.txt`. Pôvodné odborné inštrukcie autora zostali zachované v `app.py`; k nim sa automaticky pridá súbor pravidiel. Ak chcete meniť pedagogické správanie, stačí na GitHube upraviť `tutor_rules.txt` a nasadiť aktualizované súbory. Obsah korpusu JSON tým nemeníte. Zmena pravidiel aktualizuje aj kľúč vyrovnávacej pamäte výkladov. Na prvé nasadenie treba nahrať `app.py`, `pedagogical_rules.py`, `tutor_rules.txt` a ostatné bežné súbory. Nevkladajte API kľúč do repozitára. Nastavte ho cez Streamlit Secrets. Konkrétny postup evaluácie obsahuje `SPATNA_VAZBA_A_TESTY.md`. Verzia neobsahuje sledovanie nákladov v študentskom rozhraní.
