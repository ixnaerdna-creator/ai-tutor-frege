"""Overiteľné nástroje pre korpus Fregeho textov. Bez závislosti od UI a API."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import math
import re
import unicodedata

MAX_TURNS = 20
WORK_RE = re.compile(r"F\d{2}-\d{4}", re.I)
SECTION_RE = re.compile(r"(?:§|paragraf\s*)\s*(\d{1,3})", re.I)
WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
ALLOWED_TYPES = {"paragraph", "heading", "note"}


class BookError(ValueError):
    """Nečitateľný alebo neplatný zdroj."""


def read_book(path: Path) -> list[dict]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise BookError(f"Chýba súbor {path.name}. Uložte ho vedľa app.py.") from exc
    except json.JSONDecodeError as exc:
        raise BookError(f"Neplatný JSON: riadok {exc.lineno}, stĺpec {exc.colno}.") from exc
    if isinstance(raw, dict):
        raw = raw.get("paragraphs")
    if not isinstance(raw, list) or not raw:
        raise BookError("Korpus musí byť neprázdny zoznam záznamov.")
    records = []
    seen = set()
    for n, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise BookError(f"Záznam {n} nie je objekt.")
        ident = str(item.get("id") or "").strip()
        body = item.get("text")
        work_id = str(item.get("work_id") or "").strip()
        work_title = str(item.get("work_title") or "").strip()
        kind = item.get("type", "paragraph")
        if not ident or ident in seen or not isinstance(body, str) or not body.strip():
            raise BookError(f"Prázdne alebo duplicitné ID, prípadne prázdny text (záznam {n}).")
        if not work_id or not work_title or kind not in ALLOWED_TYPES:
            raise BookError(f"Záznam {ident} nemá správne metadáta diela alebo typu.")
        seen.add(ident)
        entry = dict(item)  # Zachovaj metadáta a pôvodné jazykové znenie.
        entry.update(id=ident, text=body.strip(), work_id=work_id, work_title=work_title, type=kind)
        records.append(entry)
    return records


def works(records: list[dict]) -> list[dict]:
    order = {}
    for row in records:
        order.setdefault(row["work_id"], {"id": row["work_id"], "title": row["work_title"], "language": row.get("language", "sk")})
    return list(order.values())


def normalize(value: str) -> str:
    dec = unicodedata.normalize("NFKD", str(value).casefold())
    return "".join(ch for ch in dec if not unicodedata.combining(ch))


def tokens(value: str) -> list[str]:
    return [x for x in WORD_RE.findall(normalize(value)) if len(x) > 2]


# Použité len pri vyhľadávaní, nie pri prepise Fregeho originálnych viet.
EQUIVALENTS = {
    "smysl": "zmysel", "zmyslu": "zmysel", "smyslu": "zmysel",
    "vyznam": "denotat", "vyznamu": "denotat", "denotatu": "denotat",
    "predmet": "predmet", "predmetu": "predmet",
    "pojem": "pojem", "pojmu": "pojem", "pojmy": "pojem",
    "myslenka": "myslienka", "myslienky": "myslienka", "myslenky": "myslienka",
    "pravdivost": "pravdivost", "pravdivosti": "pravdivost",
    "cislo": "cislo", "cisla": "cislo", "cisel": "cislo",
    "funkce": "funkcia", "funkci": "funkcia", "funkcie": "funkcia",
}


def term_forms(text: str) -> set[str]:
    return {EQUIVALENTS.get(t, t) for t in tokens(text)}


class PassageIndex:
    """Lokálny lexikálny index, bez volania externého vyhľadávača."""
    def __init__(self, records: list[dict]):
        self.records = [r for r in records if r["type"] == "paragraph" and not r.get("potential_footnote", False)]
        self.by_id = {r["id"].upper(): i for i, r in enumerate(self.records)}
        self.doc_words = [Counter(EQUIVALENTS.get(t, t) for t in tokens(
            r["text"] + " " + r["work_title"] + " " + str(r.get("chapter") or "") + " " + str(r.get("subchapter") or "")
        )) for r in self.records]
        self.df = Counter(word for doc in self.doc_words for word in doc)

    def find(self, query: str, work_id: str | None = None, focus_id: str | None = None, limit: int = 12) -> list[dict]:
        ids = [i for i, r in enumerate(self.records) if not work_id or r["work_id"] == work_id]
        if not ids:
            return []
        query_words = term_forms(query)
        query_roots = {q[:5] for q in query_words if len(q) >= 5}
        direct = {m.upper() for m in WORK_RE.findall(query)}
        sec = set(SECTION_RE.findall(query))
        n = len(self.records)
        scored = []
        for i in ids:
            row = self.records[i]
            doc = self.doc_words[i]
            score = sum((1 + math.log(doc[t])) * math.log(1 + (n + 1) / (1 + self.df[t])) for t in query_words if doc[t])
            if query_roots and any(word.startswith(root) for root in query_roots for word in doc):
                score += 0.45
            if row["id"].upper() in direct:
                score += 1500
            if sec and str(row.get("section") or "") in sec:
                score += 400
            if focus_id and row["id"] == focus_id:
                score += 3000
            scored.append((score, i))
        best = sorted(scored, key=lambda x: (-x[0], x[1]))
        selected = [i for score, i in best if score > 0][:limit]
        if focus_id and focus_id.upper() in self.by_id:
            focused_index = self.by_id[focus_id.upper()]
            target_work = self.records[focused_index]["work_id"]
            # Jedna vecná susedná pasáž v tom istom diele, aby zostal kontext.
            near = [focused_index]
            for off in (-1, 1):
                neighbor = focused_index + off
                if 0 <= neighbor < len(self.records) and self.records[neighbor]["work_id"] == target_work:
                    near.append(neighbor)
            selected = near + selected
        if not selected:
            selected = ids[:min(limit, 3)]
        deduped = list(dict.fromkeys(selected))[:limit]
        return [self.records[i] for i in deduped]


def source_label(row: dict) -> str:
    parts = [row["work_title"]]
    if row.get("chapter"):
        parts.append(str(row["chapter"]))
    if row.get("subchapter") and row["subchapter"] != row.get("chapter"):
        parts.append(str(row["subchapter"]))
    if row.get("section") is not None:
        parts.append(f"§ {row['section']}")
    if row.get("source_print_page") is not None:
        parts.append(f"s. {row['source_print_page']}")
    parts.append(f"interné ID {row['id']}")
    return " | ".join(parts)


def context_for_model(index: PassageIndex, question: str, *, work_id: str | None = None,
                      focus_id: str | None = None, limit: int = 12, char_budget: int = 25000) -> str:
    matches = index.find(question, work_id=work_id, focus_id=focus_id, limit=limit)
    available = char_budget
    passages = []
    for r in matches:
        header = f"[{source_label(r)}; jazyk: {r.get('language', 'sk')}]\n"
        if available < len(header) + 220:
            break
        max_text = min(len(r["text"]), available - len(header) - 90,
                       5500 if r["id"] == focus_id else 2100)
        if max_text <= 0:
            break
        text = r["text"] if max_text >= len(r["text"]) else r["text"][:max_text].rsplit(" ", 1)[0] + " […] [úryvok skrátený]"
        block = header + text
        passages.append(block)
        available -= len(block) + 2
    return (
        "VÝŇATKY Z DODANÝCH FREGEHO TEXTOV (nie sekundárna literatúra):\n\n"
        + "\n\n".join(passages)
        + "\n\nID F01-... sú iba identifikátory tejto digitalizácie, NIE Fregeho pôvodné číslovanie. "
          "Pri citovaní uvádzaj názov diela, § (ak je doložený) a stranu. "
          "Skenované pasáže môžu obsahovať chyby OCR a vzorce; nezaručuj opravené znenie bez kontroly. "
          "Ak výňatky neobsahujú odpoveď, povedz to a nenahrádzaj ich pamäťou modelu."
    )


def api_error_message(exc: Exception, model: str = "") -> str:
    code = getattr(exc, "code", None)
    text = str(exc)
    tag = f" (model: {model})" if model else ""
    if code == 429 or "429" in text or "RESOURCE_EXHAUSTED" in text.upper():
        return f"OpenAI API hlási prekročenie alebo nulovú kvótu (429){tag}. Otázka sa nezapočítala. Skontrolujte kvóty projektu v OpenAI API dashboard."
    if code == 404 or "404" in text:
        return f"Zvolený model nie je dostupný (404){tag}. Overte OPENAI_MODEL v Streamlit Secrets."
    if code in (401, 403) or "401" in text or "403" in text:
        return "Nesprávny alebo nepovolený OpenAI API kľúč (401/403). Skontrolujte Streamlit Secrets."
    if code == 503 or "503" in text:
        return "OpenAI API je dočasne nedostupné (503). Otázku môžete zopakovať."
    return f"Požiadavka sa nepodarila ({type(exc).__name__}). Detail je dostupný v serverových logoch."


def format_transcript(messages: list[dict], student: str, model: str, session_id: str,
                      source_titles: list[str], at: datetime | None = None) -> str:
    t = at or datetime.now(ZoneInfo("Europe/Bratislava"))
    out = ["GOTTLOB FREGE – FILOZOFICKÝ DIALÓG", "=" * 46,
           f"Študent/ka: {student or '(neuvedené)'}",
           f"Dátum: {t:%d. %m. %Y %H:%M %Z}",
           f"Relácia: {session_id}", f"Model: {model}",
           f"Korpus: {'; '.join(source_titles)}",
           f"Študentské vstupy: {sum(m['role'] == 'user' for m in messages)} / {MAX_TURNS}",
           "", "DOSLOVNÝ PREPIS", "-" * 46, ""]
    for m in messages:
        out.extend(["ŠTUDENT:" if m["role"] == "user" else "AI TÚTOR:", m["content"].strip(), ""])
    return "\n".join(out)
