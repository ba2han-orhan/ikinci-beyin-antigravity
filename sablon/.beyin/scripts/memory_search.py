"""Local lexical source search; incremental block cache under .beyin/scripts/.state."""
import collections
from functools import lru_cache
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata

import authority
import select_threads
from select_threads import normalize, normalize_words

# Kullanıcının kendi klasörlerini de aratmak için adlarını buraya ekle.
ROOTS = ('200-hedefler', '300-projeler', '500-kalici-bilgi', '550-derlenmis-bilgi-tabani/concepts',
         '600-araclar-ve-kaynaklar', '800-gunluk-oturum-kayitlari', '850-hafiza', '900-arsiv',
         '.agents/skills', '000-gelen-kutusu', '100-komuta-merkezi')
# Grammar/question words, not topic synonyms or benchmark query patterns.
STOP = set(normalize('ve veya ile bir bu şu o mı mi mu mü ne nasıl nerede hangi için de da '
                     'hâlâ artık şu an şimdi bugün güncel eski son ilk olarak kadar '
                     'var yok en daha her aynı ben sen biz göre sonra önce').split())
SUFFIXES = ('larindan', 'lerinden', 'larinin', 'lerinin', 'larinda', 'lerinde', 'larin', 'lerin',
            'sinin', 'sindan', 'sinde', 'sinda', 'inin', 'unun', 'dan', 'den', 'nda', 'nde',
            'lari', 'leri', 'lar', 'ler', 'ini', 'unu', 'nin', 'nda', 'nde', 'yla', 'yle')
_CAMEL_RE = re.compile(r'([a-zçğıöşü])([A-ZÇĞİÖŞÜ])')


@lru_cache(maxsize=65536)
def _strip_suffix(word):
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 5:
            return word[:-len(suffix)]
    return word


def tokens(text):
    # CamelCase boundaries also make ProjectWarehouse / Project Warehouse equivalent.
    words = normalize_words(_CAMEL_RE.sub(r'\1 \2', text))
    return [w if len(w) < 8 else _strip_suffix(w) for w in words if w not in STOP]


@lru_cache(maxsize=4096)
def _name_phrase(name):
    return ' '.join(tokens(name))


def phrase_match(name, query_phrase):
    phrase = _name_phrase(name)
    return bool(phrase and ' ' + phrase + ' ' in ' ' + query_phrase + ' ')


def aliases(meta):
    value = meta.get('aliases') or '[]'
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        if not value.startswith('[') or not value.endswith(']'):
            raise ValueError('aliases-must-be-inline-list')
        parsed = [s.strip().strip('\"\'') for s in value[1:-1].split(',') if s.strip()]
    if not isinstance(parsed, list) or any(not isinstance(s, str) or not s.strip() for s in parsed):
        raise ValueError('aliases-must-be-string-list')
    return parsed


def metadata(text):
    meta = authority.fields(text)
    if text.startswith('---\n') and meta.get('aliases') == '':
        header = text[4:text.index('\n---', 4)]
        match = re.search(r'(?m)^aliases:\s*\n((?:[ \t]*- [^\n]+\n?)+)', header)
        if match:
            names = [line.strip()[2:].strip().strip('\"\'') for line in match[1].splitlines()]
            meta['aliases'] = json.dumps(names, ensure_ascii=False)
    return meta


# Derlenmiş makaleler varsayılan aramada yok; memory_lookup.py --kb ile döner.
KB_CONCEPTS = '550-derlenmis-bilgi-tabani/concepts'
SYNONYM_PATH = '.beyin/arama/es-anlamlilar.tsv'
SYNONYM_WEIGHT = .3
EVIDENCE_DOCUMENT_WEIGHT = .5
EVIDENCE_WINDOW = 32
EXCERPT_LIMIT = 1600


def synonym_groups(path):
    groups = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        group = tuple(dict.fromkeys(tuple(tokens(term)) for term in line.split('\t')))
        if len(group) < 2 or not all(group):
            raise ValueError('invalid-synonym-group')
        groups.append(group)
    return groups


def contains_phrase(words, phrase):
    return ' ' + ' '.join(phrase) + ' ' in ' ' + ' '.join(words) + ' '


def synonym_expansions(groups, query_words):
    """Map each original phrase to equivalent phrases, with no recursive expansion."""
    equivalents = {}
    for group in groups:
        for phrase in group:
            if contains_phrase(query_words, phrase):
                alternatives = equivalents.setdefault(phrase, set())
                alternatives.update(other for other in group
                                    if not contains_phrase(query_words, other))
    return {phrase: sorted(alternatives) for phrase, alternatives in equivalents.items()
            if alternatives}


def evidence_score(block, term_weights, query_pairs, expansions):
    """Score distinct body matches in a local window, discounting distant matches."""
    words = tokens(block['text'][:EXCERPT_LIMIT])
    pairs_at = {pos: pair for pos, pair in enumerate(zip(words, words[1:]))
                if pair in query_pairs}
    matches = [(pos, (word,), term_weights[word]) for pos, word in enumerate(words)
               if word in term_weights]
    for original, alternatives in expansions.items():
        if contains_phrase(words, original):
            continue
        weight = SYNONYM_WEIGHT * sum(term_weights[word] for word in original) / len(original)
        for other in alternatives:
            matches.extend((pos, original, weight) for pos, word in enumerate(words)
                           if word == other[0] and tuple(words[pos:pos + len(other)]) == other)
    matches.sort()
    best = 0.
    for first, (start, _, _) in enumerate(matches):
        covered = set()
        covered_pairs = set()
        weight = 0.
        for following in range(first, len(matches)):
            end, term, value = matches[following]
            distance = end - start
            if distance >= EVIDENCE_WINDOW:
                break
            if term not in covered:
                covered.add(term)
                weight += value
            pair = pairs_at.get(end - 1)
            if distance and pair is not None and pair not in covered_pairs:
                covered_pairs.add(pair)
                weight += .5 * min(term_weights[word] for word in pair)
            best = max(best, weight / (1 + distance / EVIDENCE_WINDOW))
    return best


def _discover_paths(root, roots=ROOTS, exclude=()):
    root = Path(root).resolve()
    paths = []
    for prefix in roots:
        if prefix in exclude:
            continue
        for p in (root / prefix).rglob('*.md'):
            if p.is_symlink() or not p.resolve().is_relative_to(root):
                continue
            relative = p.relative_to(root)
            if {'kanit', 'node_modules'} & set(relative.parts[:-1]):
                continue
            paths.append(relative.as_posix())
    # The router belongs to the full corpus only; a narrowed search (e.g. concepts) skips it.
    if roots == ROOTS and (root / 'AGENTS.md').is_file() and (root / 'AGENTS.md').resolve().is_relative_to(root):
        paths.append('AGENTS.md')
    return sorted(set(paths))


def source_paths(root, roots=ROOTS, exclude=()):
    root = Path(root).resolve()
    paths = []
    for relative in _discover_paths(root, roots, exclude):
        if relative == 'AGENTS.md':
            paths.append(relative)
            continue
        p = root / relative
        # Evaluation reports are explicitly outside the search corpus (label leakage).
        try:
            meta = metadata(p.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            # Keep malformed sources visible to the index's skip diagnostics.
            meta = {}
        if meta.get('search_exclude', '').casefold() == 'true':
            continue
        paths.append(relative)
    return paths


def _blocks_from_lines(lines):
    """Paragraphs with original one-based source lines and containing headings."""
    begin = 0
    if lines and lines[0] == '---':
        try:
            begin = lines.index('---', 1) + 1
        except ValueError:
            raise ValueError('frontmatter-unclosed')
    section = ''
    pending = []
    start = begin + 1
    for i in range(begin, len(lines) + 1):
        line = lines[i] if i < len(lines) else ''
        if line.startswith('#') or not line.strip() or len(pending) >= 18:
            if pending:
                yield start, section, '\n'.join(pending)
                pending = []
            if line.startswith('#'):
                section = line.lstrip('#').strip()
                continue
            if not line.strip():
                continue
        if not pending:
            start = i + 1
        pending.append(line)


def blocks(text):
    """Paragraphs with original one-based source lines and containing headings."""
    return _blocks_from_lines(text.splitlines())


_SOURCE_ID_RE = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
_CACHE_VERSION = b'v2-json'
_MAX_CACHE_FILES = 4
_STATIC_CODE_HASH = None


def _code_hash():
    global _STATIC_CODE_HASH
    if _STATIC_CODE_HASH is None:
        h = hashlib.sha256(_CACHE_VERSION)
        for mod_file in (__file__, authority.__file__, select_threads.__file__):
            try:
                h.update(Path(mod_file).read_bytes())
            except OSError:
                h.update(b'<missing>')
        _STATIC_CODE_HASH = h.digest()
    return _STATIC_CODE_HASH


def _cache_signature(root, roots, exclude):
    h = hashlib.sha256(_code_hash())
    h.update(repr((sys.version_info[:2], unicodedata.unidata_version)).encode('utf-8'))
    h.update(json.dumps([list(roots), list(exclude)], ensure_ascii=False).encode('utf-8'))
    h.update(repr((SUFFIXES, SYNONYM_WEIGHT, EVIDENCE_DOCUMENT_WEIGHT, EVIDENCE_WINDOW,
                   EXCERPT_LIMIT, authority.POLICIES)).encode('utf-8'))
    syn_path = root / SYNONYM_PATH
    try:
        h.update(syn_path.read_bytes())
    except OSError:
        h.update(b'<missing>')
    return h.hexdigest()


def _load_cache(cache_path):
    was_gc = gc.isenabled()
    try:
        gc.disable()
        with cache_path.open('rb') as handle:
            data = json.load(handle)
        if isinstance(data, dict) and 'sig' in data and 'files' in data:
            return data
    except Exception:
        pass
    finally:
        if was_gc:
            gc.enable()
    return None


def _json_default(obj):
    if isinstance(obj, set):
        return list(obj)
    raise TypeError(f'Object of type {type(obj).__name__} is not JSON serializable')


def _prune_old_caches(state_dir, keep_path):
    try:
        for legacy in state_dir.glob('search-cache-*.pkl'):
            legacy.unlink(missing_ok=True)
        caches = sorted(
            (p for p in state_dir.glob('search-cache-*.json') if p != keep_path),
            key=lambda p: p.stat().st_mtime_ns,
            reverse=True,
        )
        for stale in caches[_MAX_CACHE_FILES - 1:]:
            stale.unlink(missing_ok=True)
    except OSError:
        pass


def _save_cache(cache_path, payload):
    tmp_path = None
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=cache_path.parent,
                                         prefix='.search-cache-', suffix='.tmp', delete=False) as tmp:
            tmp_path = Path(tmp.name)
            json.dump(payload, tmp, ensure_ascii=False, separators=(',', ':'), default=_json_default)
        os.replace(tmp_path, cache_path)
        _prune_old_caches(cache_path.parent, cache_path)
    except OSError:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def _parse_source(relative, path):
    try:
        raw = path.read_bytes()
        text = raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
        meta = metadata(text)
        if relative != 'AGENTS.md' and meta.get('search_exclude', '').casefold() == 'true':
            return 'excluded', None
        stable_id = meta.get('id')
        if stable_id and not _SOURCE_ID_RE.fullmatch(stable_id):
            raise ValueError('invalid-source-id')
        skill = path.name == 'SKILL.md'
        # SKILL.md: dosya adı her beceride aynı; ad ve açıklama frontmatter'da.
        title = meta.get('title') or (skill and meta.get('name')) or path.stem
        # "skill" sorgusu becerileri bulmaya devam etsin.
        names = [title, *aliases(meta), *(['skill'] if skill else [])]
        source_lines = text.splitlines()
        note_blocks = list(_blocks_from_lines(source_lines))
        if skill and meta.get('description'):
            line = next((i for i, row in enumerate(source_lines, 1)
                         if row.startswith('description:')), 1)
            note_blocks.insert(0, (line, title, meta['description']))
    except (OSError, UnicodeError) as error:
        return 'error', type(error).__name__
    except ValueError as error:
        return 'error', str(error)

    identity = stable_id or 'path:' + relative
    name_tokens = set(tokens(' '.join(names)))
    kind, priority = authority.source_kind(relative)
    if relative.startswith('900-arsiv/'):
        kind, priority = 'archive', 1
    doc = {'id': identity, 'title': names[0], 'aliases': names[1:],
           'project': meta.get('project'), 'status': meta.get('status'), 'kind': kind,
           'priority': priority, 'source': relative, 'source_sha256': hashlib.sha256(raw).hexdigest(),
           'names': name_tokens, 'meta': meta}
    file_blocks = []
    for line, section, excerpt in note_blocks:
        if normalize(section) in ('ilgili', 'ilgili kavramlar', 'kaynaklar'):
            continue  # Link lists locate notes but are not answer evidence.
        toks = tokens(excerpt + ' ' + section)
        if toks:
            freq = dict(collections.Counter(toks))
            heading = line - 2
            while heading >= 0 and not source_lines[heading].strip():
                heading -= 1
            lead = ''
            if heading >= 0 and source_lines[heading].startswith('#'):
                lead = '\n'.join(source_lines[heading:line - 1]) + '\n'
            file_blocks.append({'source': relative, 'line': line, 'section': section,
                                'text': excerpt, 'lead': lead,
                                'freq': freq, 'length': len(toks)})
    return 'ok', (stable_id, doc, file_blocks)


class SearchIndex:
    def __init__(self, root, roots=ROOTS, exclude=(), *, use_cache=True):
        self.root = Path(root).resolve()
        # Policy routing needs the authoritative source in the corpus; narrowed indexes skip it.
        # Excluding derived roots (550) keeps the authoritative corpus, so the index stays full.
        self.full = roots == ROOTS
        self.documents = {}
        self.blocks = []
        self.identities = {}
        self.skipped = []
        try:
            self.synonyms = synonym_groups(self.root / SYNONYM_PATH)
        except (OSError, ValueError):
            self.synonyms = None

        discovered = _discover_paths(self.root, roots, exclude)
        cache_path = None
        sig_hash = None
        cached = None
        if use_cache:
            corpus_key = hashlib.sha256(
                json.dumps([list(roots), list(exclude)], ensure_ascii=False).encode('utf-8')
            ).hexdigest()[:12]
            cache_path = self.root / '.beyin/scripts/.state' / f'search-cache-{corpus_key}.json'
            sig_hash = _cache_signature(self.root, roots, exclude)
            if cache_path.is_file():
                loaded = _load_cache(cache_path)
                if loaded is not None and loaded.get('sig') == sig_hash:
                    cached = loaded

        cached_files = cached.get('files', {}) if cached is not None else {}
        stat_sigs = {}
        all_hit = cached is not None and len(cached_files) == len(discovered)
        for relative in discovered:
            try:
                st = (self.root / relative).stat()
                stat_sig = [st.st_mtime_ns, st.st_ctime_ns, st.st_size, st.st_ino]
            except OSError:
                stat_sig = None
            stat_sigs[relative] = stat_sig
            if all_hit:
                entry = cached_files.get(relative)
                if stat_sig is None or entry is None or entry[0] != stat_sig:
                    all_hit = False

        if all_hit and cached.get('summary') is not None:
            self.identities, self.skipped, df_dict, self.average_length = cached['summary']
            self.df = collections.Counter(df_dict)
            for relative in discovered:
                entry = cached_files[relative]
                if entry[1] != 'ok':
                    continue
                stable_id, doc, file_blocks = entry[2]
                if stable_id and self.identities.get(stable_id) != relative:
                    continue
                doc['names'] = set(doc['names'])
                self.documents[relative] = doc
                self.blocks.extend(file_blocks)
            return

        new_files = {}
        dirty = cached is None or len(cached_files) != len(discovered)
        for relative in discovered:
            stat_sig = stat_sigs[relative]
            entry = cached_files.get(relative) if stat_sig is not None else None
            if entry is not None and entry[0] == stat_sig:
                _, status, payload = entry
                if status == 'ok':
                    payload[1]['names'] = set(payload[1]['names'])
            else:
                dirty = True
                status, payload = _parse_source(relative, self.root / relative)
            if stat_sig is not None:
                new_files[relative] = [stat_sig, status, payload]
            if status == 'excluded':
                continue
            if status == 'error':
                self.skipped.append({'source': relative, 'reason': payload})
                continue
            stable_id, doc, file_blocks = payload
            if stable_id and stable_id in self.identities:
                self.skipped.append({'source': relative, 'reason': 'duplicate-source-id'})
                continue
            if stable_id:
                self.identities[stable_id] = relative
            self.documents[relative] = doc
            self.blocks.extend(file_blocks)

        self.df = collections.Counter()
        for block in self.blocks:
            self.df.update(block['freq'].keys())
        self.average_length = sum(b['length'] for b in self.blocks) / max(1, len(self.blocks))

        if use_cache and cache_path is not None and dirty:
            summary = [self.identities, self.skipped, self.df, self.average_length]
            _save_cache(cache_path, {'sig': sig_hash, 'files': new_files, 'summary': summary})

    def lookup(self, query, historical=False, limit=3, *, enhanced=True):
        enhanced = enhanced and self.synonyms is not None
        query_words = tokens(query)
        terms = set(query_words)
        if not terms or limit <= 0:
            return []
        total = len(self.blocks)
        expansions = synonym_expansions(self.synonyms, query_words) if enhanced else {}
        extra_terms = {word for alternatives in expansions.values() for phrase in alternatives for word in phrase}
        idf = {t: math.log(1 + (total - self.df[t] + .5) / (self.df[t] + .5))
               for t in terms | extra_terms}
        expansion_weights = {
            original: {phrase: SYNONYM_WEIGHT * min(
                sum(idf[t] for t in original) / len(original),
                sum(idf[t] for t in phrase) / len(phrase))
                for phrase in alternatives}
            for original, alternatives in expansions.items()
        }
        term_weights = {term: idf[term] for term in terms}
        query_pairs = {(a, b) for a, b in zip(query_words, query_words[1:]) if a != b}
        scored = []
        evidence_by_source = collections.defaultdict(list)
        query_phrase = ' '.join(query_words)
        for block in self.blocks:
            doc = self.documents[block['source']]
            available = block['freq'].keys() | doc['names']
            matched = terms & available
            expansion_score = 0.
            if extra_terms & available:
                phrase_words = None
                for original, alternatives in expansion_weights.items():
                    if all(word in matched for word in original):
                        continue
                    best = 0.
                    for phrase, weight in alternatives.items():
                        if not all(word in available for word in phrase):
                            continue
                        if len(phrase) > 1:
                            if phrase_words is None:
                                phrase_words = [tokens(field) for field in
                                                (block['text'], block['section'], doc['title'], *doc['aliases'])]
                            if not any(contains_phrase(words, phrase) for words in phrase_words):
                                continue
                        best = max(best, weight)
                    expansion_score += best
            if not matched and not expansion_score:
                continue
            # Require a meaningful lexical connection before authority can affect ranking.
            phrase = any(phrase_match(name, query_phrase) for name in [doc['title'], *doc['aliases']])
            # Partial name overlap is a weaker signal than an explicit name phrase.
            name_weight = .75 if enhanced and not phrase else 1.5
            score = expansion_score
            for term in matched:
                freq = block['freq'].get(term, 0)
                if freq:
                    score += idf[term] * freq * 2.2 / (freq + 1.2 * (.25 + .75 * block['length'] / self.average_length))
                if term in doc['names']:
                    score += idf[term] * name_weight
            if phrase:
                score *= 1.3
            # Authority is a bounded relevance multiplier, never a global priority sort.
            if not historical:
                score *= 1 + .12 * doc['priority']
                if doc['kind'] in ('daily_log', 'archive'):
                    score *= .65
                if doc['meta'].get('superseded_by'):
                    score *= .4
            elif doc['meta'].get('superseded_by'):
                score *= 1.5  # Explicit historical mode preserves the preceding decision.
            scored.append((score, block))
            if enhanced:
                evidence_by_source[block['source']].append((score, block))
        scored.sort(key=lambda item: (-item[0], item[1]['source'], item[1]['line']))
        project_matches = set()
        if not historical:
            for doc in self.documents.values():
                if doc['kind'] == 'project_state' and any(
                        phrase_match(name, query_phrase) for name in [doc['title'], *doc['aliases']]):
                    project_matches.add(doc['source'])
            # A named project has an explicit current state owner; route to that source.
            # No date/title claims in generated concepts can assign this ownership.
            scored.sort(key=lambda item: (item[1]['source'] not in project_matches,
                                         -item[0], item[1]['source'], item[1]['line']))
        rows = []
        seen = set()
        for score, block in scored:
            source = block['source']
            if source in seen:
                continue
            doc = self.documents[source]
            chain = []
            if not historical and doc['meta'].get('superseded_by') and source.startswith(authority.KB + '/concepts/'):
                try:
                    target, chain = authority.resolve(self.root / authority.KB / 'concepts', Path(source).stem)
                except (OSError, UnicodeError):
                    continue
                except authority.AuthorityError as error:
                    if str(error) not in ('frontmatter-unclosed', 'duplicate-frontmatter-field'):
                        raise
                    continue
                source = authority.KB + '/concepts/' + target + '.md'
                # A replacement must be searched on its own terms; it cannot inherit an unrelated excerpt.
                candidates = [b for _, b in scored if b['source'] == source]
                if not candidates:
                    continue
                block = candidates[0]
                doc = self.documents[source]
            if source in seen:
                continue
            key = doc['meta'].get('decision_id')
            policy_evidence = None
            if (self.full and not historical and key in authority.POLICIES
                    and Path(source).stem == authority.POLICIES[key]['slug']):
                if doc['meta'].get('authoritative_source') != authority.POLICIES[key]['source']:
                    raise authority.AuthorityError('authority-source-mismatch')
                if any(note['source'] == authority.POLICIES[key]['source'] for note in self.skipped):
                    continue
                policy_evidence = authority.snapshot(self.root, (key,)).get(key)
                if policy_evidence is None:
                    raise authority.AuthorityError('authority-source-unavailable')
                # Check the real paragraph too; a title-only match cannot invent relevance.
                if not terms.intersection(tokens(policy_evidence['excerpt'])):
                    continue
                source = policy_evidence['source']
                if source not in self.documents:
                    raise authority.AuthorityError('authority-source-not-indexed')
                doc = self.documents[source]
                if source in seen:
                    continue
            seen.add(source)
            if enhanced and not policy_evidence:
                _, block = max(evidence_by_source[source], key=lambda candidate:
                               (evidence_score(candidate[1], term_weights, query_pairs, expansions)
                                + EVIDENCE_DOCUMENT_WEIGHT * candidate[0], -candidate[1]['line']))
            rows.append({k: doc[k] for k in ('id', 'title', 'aliases', 'project', 'status', 'source',
                                             'kind', 'priority', 'source_sha256')})
            rows[-1].update(line=block['line'], section=block['section'], text=block['text'][:EXCERPT_LIMIT],
                            score=round(score, 6), historical=historical,
                            replacement_chain=chain, verification_method='direct-source-read')
            if enhanced and block['lead'] and len(block['lead']) + len(block['text']) <= EXCERPT_LIMIT:
                rows[-1].update(line=block['line'] - block['lead'].count('\n'),
                                text=block['lead'] + block['text'])
            if policy_evidence:
                rows[-1].update(line=policy_evidence['line'], section='Yetkili karar paragrafı',
                                text=policy_evidence['excerpt'], source_sha256=policy_evidence['sha256'])
            if len(rows) >= limit:
                break
        return rows


def lookup(root, query, historical=False, limit=3):
    return SearchIndex(root).lookup(query, historical, limit)
