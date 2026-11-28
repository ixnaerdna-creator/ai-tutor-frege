"""Gottlob Frege: čítačka ôsmich textov a 20-krokový sokratovský AI tútor.

Zdroj: frege_texty.json vedľa app.py. API kľúč: iba Streamlit Secrets.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from uuid import uuid4

import streamlit as st
from pedagogical_rules import add_pedagogical_rules, rules_digest
from openai_backend import make_client as make_openai_client, generate_content

from book_reader import book_reader
from tutor_core import (
    MAX_TURNS, BookError, PassageIndex, api_error_message,
    context_for_model, format_transcript, read_book, works, source_label,
)

st.set_page_config(page_title="Gottlob Frege – Filozofický AI tútor", page_icon="📖", layout="wide")
st.markdown("""<style>
.block-container {padding-top:1.2rem;max-width:98rem;}
h1,h2,h3 {font-family:Georgia,serif;}
@media(max-width:800px){.block-container{padding-top:.65rem;}}
</style>""", unsafe_allow_html=True)
BASE = Path(__file__).resolve().parent


def secret(name: str, default=None):
    try:
        return st.secrets.get(name, os.environ.get(name, default))
    except Exception:
        return os.environ.get(name, default)


API_KEY = secret("OPENAI_API_KEY")
MODEL = str(secret("OPENAI_MODEL", "gpt-6-luna"))
THINKING = str(secret("OPENAI_REASONING_EFFORT", "medium")).lower()
if THINKING not in {"minimal", "low", "medium", "high"}:
    THINKING = "low"


@st.cache_data(show_spinner=False)
def load_corpus(path: str):
    return read_book(Path(path))


try:
    corpus = load_corpus(str(BASE / "frege_texty.json"))
except BookError as exc:
    st.error(str(exc))
    st.stop()

if not API_KEY:
    st.error("V Streamlit Secrets chýba OPENAI_API_KEY. Bez kľúča nie je možné spustiť AI výklad ani diskusiu.")
    st.stop()


@st.cache_resource(show_spinner=False)
def get_index(path: str):
    return PassageIndex(read_book(Path(path)))


@st.cache_resource(show_spinner=False)
def get_client(api_key: str):
    return make_openai_client(api_key, 120000)


idx = get_index(str(BASE / "frege_texty.json"))
client = get_client(API_KEY)
all_works = works(corpus)
work_map = {work["id"]: work for work in all_works}
book_by_id = {row["id"]: row for row in corpus}
CORPUS_HASH = hashlib.sha256(json.dumps(corpus, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def query_model(system: str, prompt: str, final: bool = False) -> str:
    # Webové vyhľadávanie ani iné externé nástroje modelu neposkytujeme.
    config = None
    response = generate_content(client, model=MODEL, contents=prompt, system=system, max_output_tokens=5500 if final else 3800, reasoning_effort=THINKING)
    answer = (response.text or "").strip()
    if not answer:
        raise RuntimeError("OpenAI vrátil prázdnu odpoveď.")
    return answer


EXPLANATION_RULES = """Si vysokoškolský filozofický tútor. Vysvetľuj výhradne
Gottloba Fregeho na základe doslovných výňatkov z poskytnutého korpusu.
Žiadne webové zdroje, iné knihy či sekundárne interpretácie; nechávaj neistotu priznanú.
Vykladaj vybraný odsek v kontexte konkrétneho diela; prepájaj so susednými
pasážami a ďalšími Fregeho textami IBA ak sú zahrnuté medzi poskytnutými podkladmi.
Rozlišuj, čo Frege hovorí priamo, od vlastnej rekonštrukcie dôsledkov.
Cituj názov diela a, ak sú uvedené, § a číslo strany; technické ID F01-0001 nie
je Fregeho vlastné označenie. Nevymýšľaj chýbajúce bibliografické údaje.
Odpovedaj zrozumiteľnou odbornou slovenčinou. Zachovaj presnú terminológiu
zdrojového prekladu; pri českom texte možno objasniť slovenský ekvivalent
v zátvorke, ale neprepisuj svojvoľne Fregeho pôvodné formulácie.
Pozor pri Begriff/Sinn/Bedeutung: neprehlasuj automaticky zmysel a denotát za totožné.
Ak je zdroj z OCR, neprezentuj pochybné vzorce ani citáty ako bezchybné.
Rozsah asi 130–240 slov: hlavná myšlienka, súvislosti, hranice výkladu.
Nevytváraj diskusnú otázku. Výklad sa nezapočítava do sokratovského dialógu.
"""

DIALOGUE_RULES = """Si sokratovský tútor vo vysokoškolskom kurze analytickej filozofie.
Diskutujete výhradne o Fregeho filozofii v rozsahu konkrétnych textových
podkladov z korpusu, ktoré dostaneš v každom kroku. Bez internetu,
sekundárnej literatúry, iných filozofov či vymýšľania stanovísk Fregeho.
Ak položená otázka nesúvisí s doloženými výňatkami, priznaj obmedzenie.
Argumentačne analyzuj predpoklady, dôsledky, námietky a možné rozpory;
rozlišuj explicitné tvrdenia autora od hypotetickej rekonštrukcie.
Po slovensky a vecne, asi 100–220 slov. Odlišuj slovenskú a českú terminológiu.
Zdrojové odkazy: názov konkrétneho diela, paragraf a strana, ak sú doložené;
ID vo formáte F08-xxxx je interné označenie digitalizácie.
Každú bežnú odpoveď ukonči jednou presnou analytickou otázkou na študenta.
Výklady získané kliknutím do čítačky NIE SÚ súčasťou dialógu.
Pri 20. študentskom vstupe odpovedz a poskytni kritické zhodnotenie dialógu:
argumentačné silné stránky, problematické body, možný posun a otvorené otázky.
Na 20. kroku už nekladieš novú otázku. Nevymýšľaj si študentove názory.
"""

# Rovnaké verziované pravidlá pre všetkých 11 tútorov; odborný prompt zostáva zachovaný.
EXPLANATION_RULES = add_pedagogical_rules(EXPLANATION_RULES, "explanation")
DIALOGUE_RULES = add_pedagogical_rules(DIALOGUE_RULES, "dialogue")
RULES_DIGEST = rules_digest()


def init_state():
    defaults = {
        "chosen_work": all_works[0]["id"],
        "dialogue_scope": "Všetky Fregeho texty",
        "selected_id": None,
        "show_explanation": False,
        "explanation": "",
        "explanation_error": "",
        "explanation_cache": {},
        "messages": [],
        "count": 0,
        "pending": None,
        "pending_failed": False,
        "pending_error": "",
        "session_id": str(uuid4())[:12],
        "student_name": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()


def changed_work():
    st.session_state.selected_id = None
    st.session_state.show_explanation = False
    st.session_state.explanation_error = ""


def reset_chat():
    st.session_state.messages = []
    st.session_state.count = 0
    st.session_state.pending = None
    st.session_state.pending_failed = False
    st.session_state.pending_error = ""
    st.session_state.session_id = str(uuid4())[:12]
    st.session_state.show_explanation = False


@st.cache_data(show_spinner=False, ttl=604800, max_entries=1500)
def shared_explanation(identifier: str, corpus_hash: str, model: str, thinking: str):
    row = book_by_id[identifier]
    evidence = context_for_model(
        idx,
        f"{row['text']} {row.get('chapter','')} {row.get('subchapter','')}",
        work_id=row["work_id"], focus_id=identifier, limit=10,
    )
    prompt = f"VYBRANÝ ODSEK: {source_label(row)}\n\n{row['text']}\n\n{evidence}\n\nVysvetli ho v kontexte Fregeho argumentu."
    return query_model(EXPLANATION_RULES, prompt)


def explain(identifier: str):
    cached = st.session_state.explanation_cache.get(identifier)
    if cached is not None:
        st.session_state.explanation = cached
        st.session_state.explanation_error = ""
        st.session_state.show_explanation = True
        return
    try:
        with st.spinner("Tútor pripravuje výklad…"):
            answer = shared_explanation(identifier, CORPUS_HASH + RULES_DIGEST, MODEL, THINKING)
    except Exception as exc:
        st.session_state.explanation = ""
        st.session_state.explanation_error = api_error_message(exc, MODEL)
        st.session_state.show_explanation = False
        print(f"[Frege explanation error] {type(exc).__name__}: {exc}")
    else:
        st.session_state.explanation_cache[identifier] = answer
        st.session_state.explanation = answer
        st.session_state.explanation_error = ""
        st.session_state.show_explanation = True


def process_pending():
    pending = st.session_state.pending
    if not pending or st.session_state.count >= MAX_TURNS:
        return
    question = pending["text"]
    scope = pending["work_id"]
    scope_title = work_map[scope]["title"] if scope else "Všetky Fregeho texty"
    previous_questions = " ".join(m["content"] for m in st.session_state.messages if m["role"] == "user")[-2500:]
    evidence = context_for_model(idx, question + "\n" + previous_questions, work_id=scope, limit=14)
    history = "\n\n".join(
        f"{'ŠTUDENT' if item['role'] == 'user' else 'TÚTOR'}: {item['content']}"
        for item in st.session_state.messages
    )[-30000:]
    last_turn = st.session_state.count == MAX_TURNS - 1
    ending = (
        "TOTO JE 20. KROK. Odpovedz, potom pridaj záverečné kritické zhodnotenie "
        "celej viditeľnej diskusie. Nepridávaj ďalšiu otázku."
        if last_turn else "Toto nie je posledný krok; odpoveď ukonči jedinou sokratovskou otázkou."
    )
    prompt = (
        f"ROZSAH DIALÓGU: {scope_title}\n\n"
        f"DOLOŽENÉ PASÁŽE:\n{evidence}\n\n"
        f"PREDCHÁDZAJÚCA DOSLOVNÁ DISKUSIA (bez výkladov odsekov):\n{history or '(začiatok)'}\n\n"
        f"VSTUP ŠTUDENTA ({st.session_state.count+1}/{MAX_TURNS}): {question}\n\n{ending}"
    )
    try:
        with st.spinner("Tútor premýšľa…"):
            answer = query_model(DIALOGUE_RULES, prompt, final=last_turn)
    except Exception as exc:
        st.session_state.pending_failed = True
        st.session_state.pending_error = api_error_message(exc, MODEL)
        print(f"[Frege dialogue error] {type(exc).__name__}: {exc}")
    else:
        st.session_state.messages.extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer},
        ])
        st.session_state.count += 1
        st.session_state.pending = None
        st.session_state.pending_failed = False
        st.session_state.pending_error = ""


if st.session_state.pending and not st.session_state.pending_failed:
    process_pending()

st.title("Gottlob Frege – Filozofický AI tútor")

st.selectbox(
    "Vyberte Fregeho text",
    options=[w["id"] for w in all_works],
    format_func=lambda work_id: work_map[work_id]["title"],
    key="chosen_work", on_change=changed_work,
)
active_work = st.session_state.chosen_work
shown_records = [r for r in corpus if r["work_id"] == active_work]

left, right = st.columns([2, 1], gap="large", vertical_alignment="top")

with left:
    st.caption("Kliknutím na odsek otvoríte jeho výklad. Vyhľadávanie a šípky fungujú v zvolenom diele.")
    reader_event = book_reader(
        data={
            "paragraphs": shown_records,
            "selected": st.session_state.selected_id,
            "bookKey": f"{active_work}-{CORPUS_HASH[:12]}",
        },
        key="frege_reader",
        width="stretch",
        height=740,
        on_selected_change=lambda: None,
    )
    selection = reader_event.selected
    if selection and selection in book_by_id:
        selected_row = book_by_id[selection]
        if selected_row["work_id"] == active_work and selected_row["type"] == "paragraph":
            st.session_state.selected_id = selection
            explain(selection)
            st.rerun()

with right:
    col_header, col_reset = st.columns([1.45, 1], vertical_alignment="center")
    with col_header:
        st.markdown(f"#### Diskusia · {st.session_state.count}/{MAX_TURNS}")
    with col_reset:
        if st.button("Vynulovať diskusiu", key="chat_reset", width="stretch"):
            reset_chat()
            st.rerun()
    st.progress(st.session_state.count / MAX_TURNS)

    if st.session_state.explanation_error and st.session_state.selected_id:
        st.error(st.session_state.explanation_error)
        if "429" in st.session_state.explanation_error:
            st.markdown("[Skontrolovať kvóty OpenAI](https://aistudio.google.com/rate-limit)")
        if st.button("Skúsiť výklad znova", width="stretch"):
            explain(st.session_state.selected_id)
            st.rerun()

    if st.session_state.show_explanation and st.session_state.selected_id:
        row = book_by_id[st.session_state.selected_id]
        st.markdown(f"**Výklad · {row['work_title']} · {row['id']}**")
        with st.container(height=210, border=False):
            st.markdown(st.session_state.explanation)
        if st.button("Zavrieť výklad", width="stretch"):
            st.session_state.show_explanation = False
            st.rerun()

    st.markdown("**Sokratovský dialóg**")
    scope = st.radio(
        "Rozsah otázok tútora", ["Všetky Fregeho texty", "Iba zvolený text"],
        key="dialogue_scope", horizontal=True,
        help="Pri každej odoslanej otázke sa použije zvolený rozsah; prebiehajúci dialóg zostáva zachovaný.",
    )
    chat_height = 240 if st.session_state.show_explanation else 385
    with st.container(height=chat_height, border=True, autoscroll=True):
        if not st.session_state.messages:
            st.caption("Položte otázku, formulujte námietku alebo skúste zrekonštruovať Fregeho argument.")
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if st.session_state.pending_failed:
        st.error(st.session_state.pending_error)
        st.info("Vaša otázka sa uložila a nezapočítala sa.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Skúsiť znova", width="stretch"):
                st.session_state.pending_failed = False
                st.rerun()
        with c2:
            if st.button("Zrušiť otázku", width="stretch"):
                st.session_state.pending = None
                st.session_state.pending_failed = False
                st.session_state.pending_error = ""
                st.rerun()
    elif st.session_state.count < MAX_TURNS:
        with st.form("new_question", border=False, clear_on_submit=True):
            question = st.text_area(
                "Vaša otázka alebo argument", height=70, max_chars=3000,
                placeholder="Ako Frege rozlišuje zmysel a denotát?",
                label_visibility="collapsed",
            )
            submit = st.form_submit_button("Odoslať tútorovi", type="primary", width="stretch")
        if submit:
            if question.strip():
                st.session_state.pending = {
                    "text": question.strip(),
                    "work_id": active_work if scope == "Iba zvolený text" else None,
                }
                st.session_state.pending_failed = False
                st.session_state.show_explanation = False
                st.rerun()
            else:
                st.warning("Najprv napíšte otázku alebo argument.")
    else:
        st.success("Dokončili ste 20 krokov. Môžete si stiahnuť celý prepis.")

    if st.session_state.messages:
        st.session_state.student_name = st.text_input(
            "Meno študenta/študentky (voliteľné)", value=st.session_state.student_name,
            placeholder="Na odovzdanie v Moodle",
        )
        transcript = format_transcript(
            st.session_state.messages, st.session_state.student_name,
            MODEL, st.session_state.session_id,
            [w["title"] for w in all_works],
        )
        st.download_button(
            "Stiahnuť celý prepis (TXT)", data=transcript.encode("utf-8-sig"),
            file_name=f"frege_dialog_{st.session_state.session_id}.txt",
            mime="text/plain", width="stretch",
        )
