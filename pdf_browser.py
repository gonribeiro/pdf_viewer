import os
import pathlib
import threading
import socket
import sys
import webbrowser
import re
import tkinter as tk
from flask import Flask, send_file, jsonify, request, render_template_string, abort

app = Flask(__name__)

# Path to the network folder (the logged-in user already has access)
try:
    from build_config import BASE_FOLDER
except ImportError:
    BASE_FOLDER = None  # dev fallback or dummy path

if BASE_FOLDER is None:
    print("BASE_FOLDER not set. Please define it in build_config.py or via variable.")
    sys.exit(1)

# --------------------------
# HTML / front-end
# --------------------------
HTML = """
<!doctype html>
<html>
<head>
    <title>PDF Viewer</title>
    <style>
        body { margin:0; font-family:Arial, sans-serif; background:#f8f9fa; font-size:12px; } /* smaller font */
        #container { display:flex; height:100vh; }
        #left { width:260px; border-right:1px solid #dee2e6; overflow:auto; padding:5px; background:#fff; position:relative; } /* smaller padding */
        #right { flex:1; background:#e9ecef; }
        h4 { margin:0 0 5px 0; font-size:14px; font-weight:500; color:#343a40; } /* smaller margin and font */

        ul { list-style:none; padding-left:0; margin:0; }
        li { margin:1px 0; } /* smaller spacing */
        li span {
            display:flex;
            align-items:center;
            padding:2px 4px; /* smaller padding */
            border-radius:3px;
            cursor:pointer;
            transition: background 0.2s;
            font-size:12px; /* smaller font */
        }
        li span:hover { background:#e2e6ea; text-decoration:none; }

        li.folder > span { font-weight:500; color:#0d6efd; }
        li.file > span { color:#495057; }
        li.empty > span { color:#6c757d; font-style:italic; cursor:default; }

        li span.selected { background-color: #0d6efd; color: white; }

        .icon { margin-right:4px; }

        .nested { display:none; padding-left:10px; } /* smaller indent */
        .active { display:block; }

        #loading {
            display:none;
            position:absolute;
            top:0; left:0; right:0; bottom:0;
            background:rgba(255,255,255,0.8);
            z-index:10;
            align-items:center;
            justify-content:center;
            font-size:14px;
            font-weight:500;
            color:#0d6efd;
        }
    </style>
</head>
<body>
<div id="container">
    <div id="left">
        <div id="loading">Loading<span id="dots"></span></div>
        <p style="font-size:11px; color:#6c757d; margin:4px 0 8px 0; display:flex; align-items:center;">
            ℹ️ Make sure the PDF Viewer app is running on your computer for this panel to work.
        </p>
        <h4>PDF Files</h4>
        <ul id="fileTree"></ul>
    </div>
    <div id="right">
        <iframe id="pdfFrame" style="width:100%; height:100%; border:0;"></iframe>
    </div>
</div>

<script>
let loadingInterval;
let navigableItems = [];
let currentIndex = -1;

// --------------------
// Loading indicator
// --------------------
function showLoading() {
    const loading = document.getElementById('loading');
    const dots = document.getElementById('dots');
    loading.style.display = 'flex';
    let dotCount = 0;
    loadingInterval = setInterval(() => {
        dotCount = (dotCount + 1) % 4;
        dots.textContent = '.'.repeat(dotCount);
    }, 500);
}

function hideLoading() {
    const loading = document.getElementById('loading');
    loading.style.display = 'none';
    clearInterval(loadingInterval);
    document.getElementById('dots').textContent = '';
}

// --------------------
// Update navigable items (files only) and reset index
// --------------------
function updateNavigableItems() {
    navigableItems = Array.from(document.querySelectorAll('#fileTree li.file > span'));
    currentIndex = -1;
}

// --------------------
// Select item by index and open if file
// --------------------
function selectItem(index) {
    if (navigableItems.length === 0) return;

    // Remove previous selection
    if (currentIndex >= 0) navigableItems[currentIndex].classList.remove('selected');

    // Update current index
    currentIndex = index;

    if (currentIndex >= 0) {
        const item = navigableItems[currentIndex];
        item.classList.add('selected');
        item.scrollIntoView({ block: 'nearest', behavior: 'smooth' });

        // Open PDF automatically
        document.getElementById('pdfFrame').src='/view?path=' + encodeURIComponent(item.getAttribute('data-path'));
    }
}

// --------------------
// Load file tree recursively
// --------------------
async function loadTree(relPath='') {
    showLoading();
    const res = await fetch('/list?path=' + encodeURIComponent(relPath));
    let items = await res.json();

    // Sort: folders Z→A, files A→Z
    items.sort((a, b) => {
        if(a.type !== b.type) return a.type === 'folder' ? -1 : 1;
        if(a.type==='folder') return b.name.localeCompare(a.name, undefined, {sensitivity:'base'}); // folders Z→A
        return a.name.localeCompare(b.name, undefined, {sensitivity:'base'}); // files A→Z
    });

    const ul = document.createElement('ul');
    if(items.length === 0){
        const liEmpty = document.createElement('li');
        liEmpty.classList.add('empty');
        liEmpty.innerHTML = '<span>No PDF files available at the moment</span>';
        ul.appendChild(liEmpty);
        hideLoading();
        return ul;
    }

    for(const item of items){
        const li = document.createElement('li');
        const icon = item.type==='folder' ? '📁' : '📄';
        const span = document.createElement('span');
        span.innerHTML = '<span class="icon">'+icon+'</span>' + item.name;
        li.appendChild(span);
        li.classList.add(item.type);

        // store path for navigation
        span.setAttribute('data-path', item.path);

        if(item.type==='folder'){
            span.addEventListener('click', async e=>{
                e.stopPropagation();
                if(li.querySelector('ul')) {
                    li.querySelector('ul').classList.toggle('active');
                } else {
                    const childUl = await loadTree(item.path);
                    childUl.classList.add('nested','active');
                    li.appendChild(childUl);
                    updateNavigableItems();
                }
            });
        } else {
            span.addEventListener('click', e=>{
                e.stopPropagation();
                updateNavigableItems(); // update list for arrow navigation
                currentIndex = navigableItems.indexOf(span); // set index to clicked file
                span.classList.add('selected');
                document.getElementById('pdfFrame').src='/view?path=' + encodeURIComponent(item.path);
            });
        }

        ul.appendChild(li);
    }

    hideLoading();
    return ul;
}

// --------------------
// Initialize tree
// --------------------
(async ()=>{
    const treeContainer = document.getElementById('fileTree');
    const tree = await loadTree('');
    treeContainer.appendChild(tree);
    updateNavigableItems();
})();

// --------------------
// Keyboard navigation (Arrow keys + Enter)
// --------------------
document.addEventListener('keydown', (e) => {
    if(navigableItems.length === 0) return;

    if(e.key === 'ArrowDown') {
        selectItem((currentIndex + 1) % navigableItems.length);
        e.preventDefault();
    } else if(e.key === 'ArrowUp') {
        selectItem((currentIndex - 1 + navigableItems.length) % navigableItems.length);
        e.preventDefault();
    } else if(e.key === 'Enter') {
        if(currentIndex >= 0) navigableItems[currentIndex].click();
    }
});
</script>
</body>
</html>
"""

# --------------------------
# Main page
# --------------------------
@app.route('/')
def index():
    return render_template_string(HTML)

# --------------------------
# Natural sort helper
# --------------------------
def natural_sort_key(name):
    return [
        int(text) if text.isdigit() else text.lower()
        for text in re.split(r'(\d+)', name)
    ]

# --------------------------
# List files and folders (sorted naturally, A → Z)
# --------------------------
@app.route('/list')
def list_files():
    rel_path = request.args.get('path', '')
    folder = os.path.normpath(os.path.join(BASE_FOLDER, rel_path))

    if not os.path.exists(folder) or not os.path.isdir(folder):
        return jsonify([])

    items = []

    for name in os.listdir(folder):
        full = os.path.join(folder, name)
        rel = os.path.join(rel_path, name)
        rel = pathlib.PureWindowsPath(rel).as_posix()

        try:
            ctime = os.path.getctime(full)
        except:
            ctime = 0

        if os.path.isdir(full):
            items.append({'type': 'folder', 'name': name, 'path': rel, 'ctime': ctime})
        elif os.path.isfile(full) and name.lower().endswith('.pdf'):
            items.append({'type': 'file', 'name': name, 'path': rel, 'ctime': ctime})

    items.sort(key=lambda x: (x['type'] != 'folder', natural_sort_key(x['name'])))
    return jsonify(items)

# --------------------------
# PDF view
# --------------------------
@app.route('/view')
def view_file():
    rel_path = request.args.get('path', '')
    file_path = os.path.normpath(os.path.join(BASE_FOLDER, rel_path))

    if not os.path.exists(file_path) or not os.path.isfile(file_path):
        return "File not found", 404

    return send_file(file_path, mimetype='application/pdf')

# --------------------------
# Single instance server logic
# --------------------------
def open_browser():
    webbrowser.open_new("http://localhost:8000")

def is_port_in_use(port: int) -> bool:
    """Check if the port is already in use"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('127.0.0.1', port)) == 0

# --------------------------
# Run Flask in a separate thread
# --------------------------
def run_flask():
    app.run(host='127.0.0.1', port=8000)

# --------------------------
# Tkinter control window
# --------------------------
def open_control_window():
    """Open a small window to manage the server; closing it exits the program"""
    root = tk.Tk()
    root.title("PDF Viewer Control")
    root.geometry("250x100")
    root.resizable(False, False)

    label = tk.Label(root, text="PDF Viewer Server is running")
    label.pack(pady=20)

    def on_close():
        print("Shutting down server...")
        sys.exit(0)  # Ends Flask and Tkinter

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()

# --------------------------
# Main entry
# --------------------------
if __name__ == '__main__':
    if is_port_in_use(8000):
        print("Server is already running. Opening browser...")
        open_browser()
        sys.exit(0)

    threading.Thread(target=run_flask, daemon=True).start()
    threading.Timer(1, open_browser).start()
    open_control_window()
