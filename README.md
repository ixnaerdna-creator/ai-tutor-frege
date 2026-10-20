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
   GEMINI_API_KEY = "VÁŠ_SÚKROMNÝ_API_KĽÚČ"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   GEMINI_THINKING_LEVEL = "low"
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
- **Skutočné Gemini API ani nasadená verejná stránka neboli testované**,
  pretože nie je k dispozícii váš API kľúč ani váš bežiaci projekt.

## 7. Lokálny štart

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Vytvorte privátny `.streamlit/secrets.toml` podľa vzoru (nepublikovať).
