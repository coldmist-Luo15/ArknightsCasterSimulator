"""Read the rank row of a named skill from a saved PRTS desktop skill table.

No browser, JS or wiki template execution. Tags are positive text evidence;
absence is not a claim that a mechanic cannot occur.
"""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

from inventory_casters import sha256


class SkillTables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.tables = []
        self.table = self.row = self.cell = None
        self.hidden = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'table':
            self.depth += 1
            classes = attrs.get('class', '').split()
            if self.table is None and 'wikitable' in classes and 'nomobile' in classes:
                self.table = []
                self.table_depth = self.depth
        if self.table is None or self.depth != self.table_depth:
            return
        if tag == 'tr':
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = []
            self.hidden = []
        elif self.cell is not None:
            if tag in ('br', 'img', 'hr', 'input', 'wbr', 'source', 'area', 'embed', 'link', 'meta', 'track', 'param', 'col', 'base'):
                if tag == 'br' and not self.hidden:
                    self.cell.append(' ')
                return
            if tag in ('script', 'style') or 'display:none' in attrs.get('style', '').replace(' ', '').lower():
                self.hidden.append(tag)
            elif self.hidden and self.hidden[-1] == tag:
                self.hidden.append(tag)

    def handle_endtag(self, tag):
        if self.table is not None and self.depth == self.table_depth:
            if tag == 'table':
                self.tables.append(self.table)
                self.table = self.row = self.cell = None
            elif tag == 'tr' and self.row is not None:
                self.table.append(self.row)
                self.row = self.cell = None
            elif tag in ('td', 'th') and self.cell is not None:
                self.row.append(' '.join(''.join(self.cell).split()))
                self.cell = None
            elif self.hidden and self.hidden[-1] == tag:
                self.hidden.pop()
        if tag == 'table':
            self.depth -= 1

    def handle_data(self, data):
        if self.cell is not None and self.depth == self.table_depth and not self.hidden:
            self.cell.append(data)


def read_page(folder, title):
    folder = Path(folder)
    manifest = json.loads((folder / 'manifest.json').read_bytes())
    source, = manifest['sources']
    for key in ('url', 'resolved_url'):
        url = urlsplit(source[key])
        if (url.scheme, url.netloc, url.path) != ('https', 'prts.wiki', '/api.php') or parse_qs(url.query).get('page') != [title]:
            raise ValueError('Wrong PRTS source: ' + title)
    raw = (folder / 'response.json').read_bytes()
    if (manifest['status'] != 'retrieved_not_simulated' or source['file'] != 'response.json'
            or len(raw) != source['bytes'] or sha256(raw) != source['sha256']):
        raise ValueError('PRTS snapshot hash/status mismatch: ' + title)
    page = json.loads(raw)['parse']
    if (page['title'] != title or manifest['page_title'] != title or page['revid'] != manifest['page_revision']
            or page['pageid'] != manifest['page_id']):
        raise ValueError('PRTS page identity mismatch: ' + title)
    parser = SkillTables()
    parser.feed(page['text'])
    parser.close()
    return parser.tables, {'title': title, 'revision': page['revid'], 'page_id': page['pageid'],
                           'url': source['url'], 'sha256': source['sha256']}


def rank_evidence(tables, name, rank_label, sp):
    matches = []
    for table in tables:
        if not table or name not in table[0]:
            continue
        matches.extend(row for row in table[1:] if row and row[0] == rank_label)
    if len(matches) != 1 or len(matches[0]) != 5:
        return {'status': 'unresolved_rank_row', 'matching_rows': len(matches)}
    rank, description, init_sp, cost, duration = matches[0]
    data = {'rank': rank, 'description': description, 'initial_sp_text': init_sp,
            'sp_cost_text': cost, 'duration_text': duration}
    if not description or (init_sp, cost) != (str(sp['initSp']), str(sp['spCost'])):
        return {**data, 'status': 'unresolved_row_parameters'}
    # Match explicit clauses, not e.g. “召唤物持续时间无限”, “不可充能”, or an infinitely long beam.
    infinite = re.search(r'(?:^|[\s，。；;（(])(?:技能)?持续时间无限(?=$|[\s，。；;）)（(])', description)
    charges = re.findall(r'(?:^|[\s，。；;（(])可充能\s*(\d+)\s*次', description)
    if len(set(charges)) > 1:
        return {**data, 'status': 'unresolved_charge_wording'}
    return {**data, 'status': 'matched',
            'infinite_duration_text': '持续时间无限' if infinite else None,
            'storable_uses_text_count': int(charges[0]) if charges else None}
