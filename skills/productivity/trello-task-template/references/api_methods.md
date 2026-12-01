# Trello API Wrapper Reference

The Python wrapper at `tools/trello/trello_api.py` implements methods to interact with Trello programmatically.

## Getting Board Context

```python
from trello_api import TrelloAPI
api = TrelloAPI()

board = api.get_board('q980RCmi')  # shortLink or board ID
lists = {l['id']: l['name'] for l in api.get_lists(board['id'])}
labels = {l['id']: l['name'] for l in api.get_labels(board['id'])}
members = {m['id']: (m.get('fullName') or m.get('username')) for m in api.get_board_members(board['id'])}
```

## Core Card Operations

### Create Card
```python
card = api.create_card(
    list_id='ABC123',  # from `lists` lookup
    name='Card Title',
    desc='Optional description',
    idMembers=['DEF456'],  # optional member assignment
    idLabels=['GHI789'],   # optional label assignment
    due='2026-10-29T16:59:00.000Z'  # optional ISO 8601 UTC date
)
```

### Update Card
Changes update the card in place; use `put()` for field updates:

```python
# Mark task done while keeping due date
api.put(f'/cards/{card_id}', {'dueComplete': 'true'})

# Move card to DONE column (used only when moving, not simple completion)
api.put(f'/cards/{card_id}', {'closed': 'true'})
```

## Checklist Operations

### Create Checklist
```python
cl = api.add_checklist(card_id='ABC123', name='Checklist Name')
# Returns dict with 'id' and 'name'
```

### Add Single Item to Checklist
```python
api.post(f'/checklists/{cl["id"]}/checkItems', {'name': 'Item to check'})
```