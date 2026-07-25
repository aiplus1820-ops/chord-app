import re

NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
NOTE_ALIASES = {
    'Db': 'C#', 'Eb': 'D#', 'Gb': 'F#', 'Ab': 'G#', 'Bb': 'A#',
    'Cb': 'B', 'E#': 'F', 'Fb': 'E', 'B#': 'C'
}

KEY_NOTES = {
    'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3,
    'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8,
    'A': 9, 'A#': 10, 'Bb': 10, 'B': 11, 'Cb': 11
}

CHORD_PATTERN = re.compile(
    r'[A-G][#b]?(?:m|dim|aug|sus|M|Maj|maj|min|maj7|min7|dim7|aug7|sus2|sus4|add[0-9]+)?'
    r'(?:[0-9]+)?(?:sus[0-9])?(?:add[0-9]+)?(?:\/[A-G][#b]?)?'
)

def note_to_index(note):
    n = NOTE_ALIASES.get(note, note)
    if n in NOTES:
        return NOTES.index(n)
    raise ValueError(f"Unknown note: {note}")

def index_to_note(idx):
    return NOTES[idx % 12]

def transpose_note(note, semitones):
    try:
        idx = note_to_index(note)
        return index_to_note(idx + semitones)
    except ValueError:
        return note

def transpose_chord(chord, semitones):
    if not chord or chord == '%':
        return chord
    
    has_slash_prefix = chord.startswith('/')
    clean = chord[1:] if has_slash_prefix else chord
    
    m = re.match(r'^([A-G][#b]?)(.*)$', clean)
    if not m:
        return chord
    
    root = m.group(1)
    rest = m.group(2)
    
    new_root = transpose_note(root, semitones)
    
    slash_m = re.search(r'/([A-G][#b]?)$', rest)
    if slash_m:
        bass = slash_m.group(1)
        new_bass = transpose_note(bass, semitones)
        rest = rest[:slash_m.start()] + '/' + new_bass
    
    result = new_root + rest
    if has_slash_prefix:
        result = '/' + result
    return result

def transpose_chord_in_text(text, semitones):
    result = []
    i = 0
    while i < len(text):
        m = CHORD_PATTERN.match(text, i)
        if m and m.start() == i:
            chord = m.group(0)
            # Check if it's part of a word - chords should be bounded by spaces, newlines, or start/end
            before = text[i-1] if i > 0 else ' '
            after = text[m.end()] if m.end() < len(text) else ' '
            # Only transpose standalone chords (not part of words)
            allowed_before = ' \t\n\r(|/'
            allowed_after = ' \t\n\r),.;:!?-/|'
            if before in allowed_before and after in allowed_after:
                transp = transpose_chord(chord, semitones)
                result.append(transp)
            else:
                # Check if it might be a chord with adjacent non-letter context
                if chord in ['E', 'A', 'D', 'G', 'C', 'F', 'B'] and len(chord) == 1:
                    if before in allowed_before and after in allowed_after:
                        transp = transpose_chord(chord, semitones)
                        result.append(transp)
                    else:
                        result.append(chord)
                else:
                    result.append(chord)
            i = m.end()
        else:
            result.append(text[i])
            i += 1
    return ''.join(result)

def get_key_from_text(text):
    key_match = re.search(r'Key\s+of\s+([A-G][#b]?)', text, re.IGNORECASE)
    if key_match:
        return key_match.group(1)
    
    # Count chord occurrences to detect key
    chord_counts = {}
    for m in CHORD_PATTERN.finditer(text):
        chord = m.group(0)
        root = re.match(r'([A-G][#b]?)', chord)
        if root:
            note = root.group(1)
            note = NOTE_ALIASES.get(note, note)
            if note in NOTES:
                chord_counts[note] = chord_counts.get(note, 0) + 1
    
    if not chord_counts:
        return None
    
    most_common = max(chord_counts, key=chord_counts.get)
    return most_common

def extract_text_from_pdf(pdf_path):
    import fitz
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text

WORD_CHORD_PATTERN = re.compile(
    r'^/?[A-G][#b]?(?:m|dim|aug|sus|M|Maj|maj|min|maj7|min7|dim7|aug7|sus2|sus4|add[0-9]+)?'
    r'(?:[0-9]+)?(?:sus[0-9])?(?:add[0-9]+)?(?:\/[A-G][#b]?)?$'
)

def transpose_pdf_keep_format(input_path, output_path, semitones,
                               original_key=None, target_key=None,
                               add_title=""):
    import fitz
    doc = fitz.open(input_path)
    
    def merge_adjacent_chord_words(words_list):
        merged = []
        used = set()
        sorted_w = sorted(words_list, key=lambda w: (w[1], w[0]))
        
        for i, w in enumerate(sorted_w):
            if i in used:
                continue
            text = w[4]
            bx0, by0, bx1, by1 = w[:4]
            
            if WORD_CHORD_PATTERN.match(text):
                chord_text = text
                j = i + 1
                while j < len(sorted_w) and j not in used:
                    nxt = sorted_w[j]
                    nx0, ny0, nx1, ny1 = nxt[:4]
                    ntxt = nxt[4]
                    
                    same_line = abs(ny0 - by0) < 5
                    adjacent = nx0 - bx1 < 3
                    
                    if same_line and adjacent and ntxt in ('#', 'b'):
                        chord_text += ntxt
                        used.add(j)
                        bx1 = nx1
                        by1 = max(by1, ny1)
                        j += 1
                    else:
                        break
                
                merged.append((bx0, by0, bx1, by1, chord_text))
                used.add(i)
            else:
                merged.append(w)
        
        return merged
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        raw_words = page.get_text("words")
        words = merge_adjacent_chord_words(raw_words)
        
        changes = []
        
        for w in words:
            text = w[4]
            bbox = fitz.Rect(w[0], w[1], w[2], w[3])
            
            if WORD_CHORD_PATTERN.match(text):
                should_skip = False
                if original_key and target_key:
                    lower = text.lower()
                    if 'key of' in lower:
                        should_skip = True
                    elif 'tono' in lower:
                        should_skip = True
                    elif lower == target_key.lower() and len(text) <= 2 and w[0] > 400:
                        should_skip = True
                
                if not should_skip:
                    transp = transpose_chord(text, semitones)
                    if transp != text:
                        changes.append((bbox, transp, text))
        
        for bbox, _, _ in changes:
            page.add_redact_annot(bbox, fill=(1, 1, 1))
        
        page.apply_redactions()
        
        for bbox, new_text, _ in changes:
            h = bbox.y1 - bbox.y0
            fs = max(5, min(h / 1.375, 24))
            ins_y = bbox.y0 + fs * 1.075
            page.insert_text(
                (bbox.x0, ins_y), new_text,
                fontname="helv", fontsize=fs, color=(0, 0, 0)
            )
    
    if add_title:
        page0 = doc[0]
        page0.insert_text(
            (54, 45), add_title,
            fontname="helv", fontsize=9, color=(0.4, 0.4, 0.4)
        )
    
    doc.save(output_path, garbage=4, deflate=True)
    doc.close()

def generate_pdf(text, output_path, title="Canción Transpuesta"):
    from fpdf import FPDF
    
    pdf = FPDF(orientation='P', unit='mm', format='letter')
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    
    pdf.add_font('Liberation', '', '/usr/share/fonts/liberation-sans-fonts/LiberationSans-Regular.ttf', uni=True)
    pdf.add_font('Liberation', 'B', '/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf', uni=True)
    
    pdf.set_font('Liberation', 'B', 11)
    pdf.cell(0, 6, title, ln=True, align='C')
    pdf.ln(3)
    
    pdf.set_font('Liberation', '', 7)
    
    for line in text.split('\n'):
        line = line.replace('\x0c', '')
        while len(line) > 110:
            pdf.cell(0, 3.5, line[:110], ln=True)
            line = ' ' + line[110:]
        pdf.cell(0, 3.5, line, ln=True)
        if len(line) == 0:
            pdf.ln(1)
    
    pdf.output(output_path)
