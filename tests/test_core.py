from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tutor_core import (BookError, PassageIndex, read_book, context_for_model, works,
                        format_transcript, source_label)

CORPUS = Path(__file__).resolve().parents[1] / 'frege_texty.json'


def test_work_order_and_metadata():
    rows = read_book(CORPUS)
    assert len(works(rows)) == 8
    assert works(rows)[0]['title'] == 'O zmysle a denotáte'
    assert works(rows)[-1]['title'].startswith('Základy aritmetiky')
    assert len({r['id'] for r in rows}) == len(rows)
    assert len([r for r in rows if r['type'] == 'paragraph']) == 1293


def test_selected_paragraph_kept():
    idx = PassageIndex(read_book(CORPUS))
    x = idx.find('zmysel', focus_id='F01-0002', work_id='frege-01')
    assert x[0]['id'] == 'F01-0002'
    assert all(item['work_id'] == 'frege-01' for item in x)


def test_section_search_original_paragraph_numbers():
    idx = PassageIndex(read_book(CORPUS))
    x = idx.find('§ 29', work_id='frege-08')
    assert x and all(r['work_id'] == 'frege-08' for r in x)
    assert x[0]['section'] == 29


def test_cross_work_search_and_czech_terms():
    idx = PassageIndex(read_book(CORPUS))
    x = idx.find('smysl a význam')
    assert x
    assert any(r['work_id'] == 'frege-01' for r in x)
    assert any(r['work_id'] in {'frege-05', 'frege-06'} for r in x)


def test_context_preserves_source_citations():
    idx = PassageIndex(read_book(CORPUS))
    s = context_for_model(idx, 'Definícia čísla', work_id='frege-08', focus_id='F08-0241')
    assert 'interné ID' in s and 'F08-0241' in s
    assert '§ 29' in s
    assert len(s) < 29000


def test_transcript_count():
    s = format_transcript([{'role':'user','content':'Otázka'},
                           {'role':'assistant','content':'Odpoveď'}], '', 'test-model',
                          'abc', ['O zmysle a denotáte'])
    assert '1 / 20' in s
    assert 'Otázka' in s and 'GOTTLOB FREGE' in s


def test_invalid_duplicate_id(tmp_path):
    p = tmp_path / 'data.json'
    rows = [{'id':'F01-0001','text':'A','work_id':'f01','work_title':'Test','type':'paragraph'}]
    p.write_text(json.dumps(rows+rows), encoding='utf-8')
    try:
        read_book(p)
    except BookError:
        pass
    else:
        raise AssertionError('Duplicate ID must fail')
