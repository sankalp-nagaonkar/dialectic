"""Continue completed debates without changing the original."""
import re
import shutil
import sqlite3

from debate import ARCHIVES, EX, RE, WR, Note, round_target
from engine import Run
import storage


def available(archives=ARCHIVES):
    return storage.finished(archives)


def restore(run_id, total, checkpoint, notify, archives=ARCHIVES):
    if not isinstance(run_id, str) or not re.fullmatch('[0-9a-f]{32}', run_id):
        raise ValueError('Invalid saved debate.')
    info = next((row for row in available(archives) if row['id'] == run_id), None)
    if not info:
        raise ValueError('Choose a finished debate with rounds remaining.')
    completed = info['completed']
    round_target(total, completed+1)
    events = iter(storage.history(archives, run_id))
    brief = next(events)['text']
    turns, notes, memo = [], [], None
    for e in events:
        if e['kind'] == 'turn':
            if e['speaker'] == WR:
                memo = e['text']
                continue
            if (e['round'], e['speaker']) != (len(turns)//2+1, (EX, RE)[len(turns)%2]):
                raise ValueError('Saved debate has a missing or out-of-order turn.')
            turns.append({k: e[k] for k in ('round', 'speaker', 'text')})
        elif e['kind'] == 'note':
            notes.append(Note(e['text'], e['target']))
        elif e['kind'] == 'delivered':
            for i in e['note_ids']:
                notes[i].delivered[e['role']] = e['round']
    if not memo or len(turns) != 2*completed:
        raise ValueError('The debate has no complete checkpoint.')
    run = Run(brief, total, checkpoint, notify, archives=archives)
    run.d.turns, run.d.notes = turns, notes
    run.d.restored_turns, run.d.previous_memo = len(turns), memo
    copied = []
    try:
        # Finished runs have closed all notebook writers. Keep each role isolated.
        for suffix in ('.explorer.notebook.sqlite', '.researcher.notebook.sqlite'):
            book = archives/(run_id+suffix)
            if book.is_file() and not book.is_symlink():
                child = archives/(run.id+suffix)
                child.touch(mode=0o600, exist_ok=False)
                copied.append(child)
                shutil.copyfile(book, child)
        storage.fork(archives, run_id, run.id, completed, total)
    except (OSError, sqlite3.Error) as exc:
        for child in copied:
            child.unlink(missing_ok=True)
        raise ValueError('Could not save the continuation. The original is unchanged.') from exc
    run.status = 'Paused'
    return run
