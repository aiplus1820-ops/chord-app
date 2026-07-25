import os
import sys
import re
import shutil
from flask import Flask, render_template, request, send_from_directory, redirect, url_for
from werkzeug.utils import secure_filename
from chord_transposer import (
    extract_text_from_pdf, transpose_chord_in_text,
    generate_pdf, transpose_pdf_keep_format,
    get_key_from_text,
    NOTES, KEY_NOTES, note_to_index
)

def get_base_path():
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))

def get_data_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, template_folder=os.path.join(get_base_path(), 'templates'))
app.config['UPLOAD_FOLDER'] = os.path.join(get_data_path(), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
app.secret_key = os.urandom(24).hex()

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/', methods=['GET'])
def index():
    return render_template('index.html', notes=NOTES)

@app.route('/transpose', methods=['POST'])
def transpose():
    if 'pdf' not in request.files:
        return render_template('index.html', notes=NOTES, error='No se subió ningún archivo')
    
    file = request.files['pdf']
    if file.filename == '':
        return render_template('index.html', notes=NOTES, error='No se seleccionó ningún archivo')
    
    if not allowed_file(file.filename):
        return render_template('index.html', notes=NOTES, error='Solo se permiten archivos PDF')
    
    target_key = request.form.get('target_key', '').strip()
    original_key = request.form.get('original_key', '').strip()
    
    if not target_key:
        return render_template('index.html', notes=NOTES, error='Debes seleccionar el tono destino')
    
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    try:
        text = extract_text_from_pdf(filepath)
        
        if not original_key:
            detected = get_key_from_text(text)
            if detected:
                original_key = detected
        
        if not original_key:
            return render_template('index.html', notes=NOTES, error='No se pudo detectar el tono original. Selecciona el tono original manualmente.')
        
        semitones = KEY_NOTES[target_key] - KEY_NOTES[original_key]
        
        output_filename = f'transposed_{filename}'
        output_filepath = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
        
        title = f"Transpuesto de {original_key} a {target_key}"
        transpose_pdf_keep_format(
            filepath, output_filepath, semitones,
            original_key=original_key, target_key=target_key,
            add_title=title
        )
        
        # Also generate a text preview
        lines = text.split('\n')
        transposed_lines = []
        for line in lines:
            transposed_lines.append(transpose_chord_in_text(line, semitones))
        transposed_text = '\n'.join(transposed_lines)
        transposed_text = re.sub(r'\bKey\s+of\s+[A-G][#b]?\b', f'Key of {target_key}', transposed_text, flags=re.IGNORECASE)
        transposed_text = re.sub(r'\bTono\s+[A-G][#b]?\b', f'Tono {target_key}', transposed_text, flags=re.IGNORECASE)
        
        return render_template(
            'result.html',
            original_key=original_key,
            target_key=target_key,
            semitones=semitones,
            transposed_text=transposed_text[:3000],
            output_filename=output_filename
        )
    except Exception as e:
        return render_template('index.html', notes=NOTES, error=f'Error al procesar: {str(e)}')
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)

@app.route('/download/<filename>')
def download(filename):
    safe = secure_filename(filename)
    return send_from_directory(
        app.config['UPLOAD_FOLDER'],
        safe,
        as_attachment=True,
        mimetype='application/pdf',
        download_name=safe
    )

def run_server(host='0.0.0.0', port=5000, debug=False):
    app.run(host=host, port=port, debug=debug)

if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    app.run(host='0.0.0.0', port=port, debug=False)
