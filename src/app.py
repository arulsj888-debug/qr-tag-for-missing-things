import io
import json
import base64
import urllib.parse
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers import RoundedModuleDrawer, SquareModuleDrawer, GappedSquareModuleDrawer
from qrcode.image.styles.colormasks import SolidFillColorMask
from flask import Flask, request, render_template_string

app = Flask(__name__)

# ---------------------------------------------------------------------------
# SHARED HELPERS
# ---------------------------------------------------------------------------

SHARED_CSS = """
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: 'Segoe UI', system-ui, sans-serif;
  background: #0a0a0a; color: #e8e8e8;
  min-height: 100vh; display: flex;
  align-items: center; justify-content: center; padding: 24px;
}
.container { width: 100%; max-width: 560px; }
.header { margin-bottom: 32px; }
.header h1 { font-size: 22px; font-weight: 600; letter-spacing: -.3px; color: #fff; }
.header p  { margin-top: 6px; font-size: 13px; color: #666; line-height: 1.5; }
.card { background: #111; border: 1px solid #222; border-radius: 12px; padding: 28px; }
.section-label {
  font-size: 10px; font-weight: 700; letter-spacing: 1px;
  text-transform: uppercase; color: #333;
  margin: 22px 0 14px; padding-bottom: 8px; border-bottom: 1px solid #1a1a1a;
}
.section-label:first-child { margin-top: 0; }
.field { margin-bottom: 14px; }
.field label {
  display: flex; align-items: center; gap: 6px;
  font-size: 11px; font-weight: 600; letter-spacing: .8px;
  text-transform: uppercase; color: #555; margin-bottom: 6px;
}
.field label .opt { font-size: 10px; font-weight: 400; text-transform: none; letter-spacing: 0; color: #333; }
.field input, .field select, .field textarea {
  width: 100%; padding: 11px 14px;
  background: #0a0a0a; border: 1px solid #2a2a2a; border-radius: 8px;
  color: #e8e8e8; font-size: 14px; outline: none;
  transition: border-color .2s; font-family: inherit;
}
.field input::placeholder, .field textarea::placeholder { color: #3a3a3a; }
.field input:focus, .field select:focus, .field textarea:focus { border-color: #555; }
.field textarea { resize: vertical; min-height: 72px; }
.field select option { background: #111; }
.btn {
  width: 100%; margin-top: 8px; padding: 13px;
  background: #fff; color: #000; border: none; border-radius: 8px;
  font-size: 14px; font-weight: 600; letter-spacing: .3px;
  cursor: pointer; transition: background .2s, transform .1s;
}
.btn:hover { background: #e0e0e0; }
.btn:active { transform: scale(.99); }
.divider { border: none; border-top: 1px solid #1e1e1e; margin: 28px 0; }
.qr-result { text-align: center; }
.qr-result p.label {
  font-size: 11px; font-weight: 600; letter-spacing: .8px;
  text-transform: uppercase; color: #555; margin-bottom: 16px;
}
.qr-result img { border: 8px solid #fff; border-radius: 10px; max-width: 200px; }
.qr-actions { margin-top: 16px; }
.btn-download {
  display: block; width: 100%; padding: 11px; border-radius: 8px;
  font-size: 13px; font-weight: 600; letter-spacing: .2px;
  cursor: pointer; text-decoration: none; text-align: center;
  transition: opacity .2s, transform .1s; background: #fff; color: #000;
}
.btn-download:hover { opacity: .85; }
.btn-download:active { transform: scale(.98); }
"""

# ---------------------------------------------------------------------------
# QR STYLE OPTIONS
# ---------------------------------------------------------------------------

QR_STYLE_CSS = """
.qr-style-grid {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-top: 4px;
}
.qr-style-opt { position: relative; cursor: pointer; }
.qr-style-opt input[type=radio] { position: absolute; opacity: 0; width: 0; height: 0; }
.qr-style-opt .swatch {
  display: flex; flex-direction: column; align-items: center; gap: 6px;
  padding: 10px 6px; border: 2px solid #222; border-radius: 9px;
  transition: border-color .2s; background: #0a0a0a;
}
.qr-style-opt input:checked + .swatch { border-color: #fff; }
.qr-style-opt .swatch .preview {
  width: 38px; height: 38px; border-radius: 5px;
  display: flex; align-items: center; justify-content: center; font-size: 18px;
}
.qr-style-opt .swatch span { font-size: 10px; color: #555; text-align: center; }
.shape-row { display: flex; gap: 10px; margin-top: 4px; }
.shape-opt { position: relative; flex: 1; cursor: pointer; }
.shape-opt input[type=radio] { position: absolute; opacity: 0; width: 0; height: 0; }
.shape-opt .swatch {
  display: flex; align-items: center; justify-content: center; gap: 8px;
  padding: 10px; border: 2px solid #222; border-radius: 9px;
  background: #0a0a0a; transition: border-color .2s;
  font-size: 12px; color: #555;
}
.shape-opt input:checked + .swatch { border-color: #fff; color: #fff; }
"""

QR_STYLE_HTML = """
<div class="section-label">QR Style</div>
<div class="field">
  <label>Color Theme</label>
  <div class="qr-style-grid">
    <label class="qr-style-opt">
      <input type="radio" name="qr_color" value="bw" checked>
      <div class="swatch">
        <div class="preview" style="background:#fff; border:1px solid #333;">
          <svg width="22" height="22" viewBox="0 0 5 5" fill="#000">
            <rect x="0" y="0" width="2" height="2"/><rect x="3" y="0" width="2" height="2"/>
            <rect x="0" y="3" width="2" height="2"/><rect x="2" y="2" width="1" height="1"/>
          </svg>
        </div>
        <span>Classic</span>
      </div>
    </label>
    <label class="qr-style-opt">
      <input type="radio" name="qr_color" value="dark">
      <div class="swatch">
        <div class="preview" style="background:#111; border:1px solid #333;">
          <svg width="22" height="22" viewBox="0 0 5 5" fill="#fff">
            <rect x="0" y="0" width="2" height="2"/><rect x="3" y="0" width="2" height="2"/>
            <rect x="0" y="3" width="2" height="2"/><rect x="2" y="2" width="1" height="1"/>
          </svg>
        </div>
        <span>Dark</span>
      </div>
    </label>
    <label class="qr-style-opt">
      <input type="radio" name="qr_color" value="red">
      <div class="swatch">
        <div class="preview" style="background:#fff; border:1px solid #333;">
          <svg width="22" height="22" viewBox="0 0 5 5" fill="#c0392b">
            <rect x="0" y="0" width="2" height="2"/><rect x="3" y="0" width="2" height="2"/>
            <rect x="0" y="3" width="2" height="2"/><rect x="2" y="2" width="1" height="1"/>
          </svg>
        </div>
        <span>Red</span>
      </div>
    </label>
    <label class="qr-style-opt">
      <input type="radio" name="qr_color" value="blue">
      <div class="swatch">
        <div class="preview" style="background:#fff; border:1px solid #333;">
          <svg width="22" height="22" viewBox="0 0 5 5" fill="#1a6ed8">
            <svg width="22" height="22" viewBox="0 0 5 5" fill="#1a6ed8">
            <rect x="0" y="0" width="2" height="2"/><rect x="3" y="0" width="2" height="2"/>
            <rect x="0" y="3" width="2" height="2"/><rect x="2" y="2" width="1" height="1"/>
          </svg>
        </div>
        <span>Blue</span>
      </div>
    </label>
  </div>
</div>
<div class="field">
  <label>Module Shape</label>
  <div class="shape-row">
    <label class="shape-opt">
      <input type="radio" name="qr_shape" value="square" checked>
      <div class="swatch">&#9632; Square</div>
    </label>
    <label class="shape-opt">
      <input type="radio" name="qr_shape" value="rounded">
      <div class="swatch">&#9679; Rounded</div>
    </label>
    <label class="shape-opt">
      <input type="radio" name="qr_shape" value="gapped">
      <div class="swatch">&#8862; Gapped</div>
    </label>
  </div>
</div>
"""

# ---------------------------------------------------------------------------
# LANDING PAGE
# ---------------------------------------------------------------------------

LANDING_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Smart Tag Generator</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    """ + SHARED_CSS + """
    .container { max-width: 560px; }
    .type-grid { display: grid; grid-template-columns: 1fr; gap: 14px; }
    .type-card {
      display: flex; align-items: flex-start; gap: 18px;
      padding: 20px; background: #111; border: 1px solid #222;
      border-radius: 12px; text-decoration: none; color: inherit;
      transition: border-color .2s, background .2s; cursor: pointer;
    }
    .type-card:hover { border-color: #444; background: #141414; }
    .type-icon {
      width: 46px; height: 46px; border-radius: 10px;
      display: flex; align-items: center; justify-content: center;
      font-size: 22px; flex-shrink: 0;
    }
    .type-info h2 { font-size: 15px; font-weight: 600; color: #fff; margin-bottom: 4px; }
    .type-info p  { font-size: 12px; color: #555; line-height: 1.5; }
    .type-tag {
      margin-top: 6px; display: inline-block;
      padding: 2px 8px; border-radius: 999px;
      font-size: 10px; font-weight: 600; letter-spacing: .5px;
      text-transform: uppercase;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Smart Tag Generator</h1>
      <p>Choose the type of tag you want to create.</p>
    </div>
    <div class="type-grid">

      <a href="/lost" class="type-card">
        <div class="type-icon" style="background:#1a1a1a;">&#128274;</div>
        <div class="type-info">
          <h2>Lost Item Tag</h2>
          <p>For bags, wallets, keys, laptops — anything you might lose. Shows contact buttons when scanned. Your phone and email stay hidden.</p>
          <span class="type-tag" style="background:#1e1e1e; color:#666;">Call &middot; SMS &middot; Email &middot; WhatsApp</span>
        </div>
      </a>

      <a href="/helmet" class="type-card">
        <div class="type-icon" style="background:#1a0000;">&#128657;</div>
        <div class="type-info">
          <h2>Helmet / Medical ID Tag</h2>
          <p>For riders and cyclists. Stores blood group, medical notes, emergency contacts and address. Critical in an accident — anyone who scans gets everything they need.</p>
          <span class="type-tag" style="background:#2a0000; color:#a04040;">Medical Emergency Use</span>
        </div>
      </a>

      <a href="/custom" class="type-card">
        <div class="type-icon" style="background:#0a0a1a;">&#9998;</div>
        <div class="type-info">
          <h2>Custom Tag</h2>
          <p>Build your own. Add as many fields as you want with your own labels. Useful for equipment, packages, pets, vehicles — anything.</p>
          <span class="type-tag" style="background:#0e0e2a; color:#4a4a8a;">Fully Customizable</span>
        </div>
      </a>

    </div>
  </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# LOST ITEM ADMIN FORM
# ---------------------------------------------------------------------------

LOST_ADMIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Lost Item Tag</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>""" + SHARED_CSS + QR_STYLE_CSS + """</style>
</head>
<body>
  <div class="container">
    <div class="header">
      <a href="/" style="font-size:12px;color:#444;text-decoration:none;">&#8592; Back</a>
      <h1 style="margin-top:10px;">Lost Item Tag</h1>
      <p>Owner details encoded into the QR — no database needed.</p>
    </div>
    <div class="card">
      <form method="POST" action="/lost">

        <div class="section-label">Owner Info</div>
        <div class="field">
          <label>Owner Name</label>
          <input type="text" name="name" placeholder="e.g. Arul" required>
        </div>
        <div class="field">
          <label>Phone Number</label>
          <input type="tel" name="phone" placeholder="e.g. +919876543210" required>
        </div>
        <div class="field">
          <label>Email Address</label>
          <input type="email" name="email" placeholder="e.g. arul@email.com" required>
        </div>

        <div class="section-label">Optional Contacts</div>
        <div class="field">
          <label>WhatsApp Number <span class="opt">(optional)</span></label>
          <input type="tel" name="whatsapp" placeholder="e.g. +919876543210">
        </div>
        <div class="field">
          <label>Profile / Social URL <span class="opt">(optional)</span></label>
          <input type="url" name="profile" placeholder="https://linkedin.com/in/yourname">
        </div>

        <div class="section-label">Location</div>
        <div class="field">
          <label>Drop-off Location URL <span class="opt">(optional)</span></label>
          <input type="url" name="map_link" placeholder="https://maps.google.com/...">
        </div>

        """ + QR_STYLE_HTML + """

        <button type="submit" class="btn">Generate QR Tag</button>
      </form>

      {% if qr_code %}
        <hr class="divider">
        <div class="qr-result">
          <p class="label">Your QR Tag</p>
          <img src="data:image/png;base64,{{ qr_code }}" alt="QR Code">
          <div class="qr-actions">
            <a class="btn-download" href="data:image/png;base64,{{ qr_code }}" download="lost-item-qr.png">Download QR</a>
          </div>
        </div>
      {% endif %}
    </div>
  </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# HELMET / MEDICAL ADMIN FORM
# ---------------------------------------------------------------------------

HELMET_ADMIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Helmet / Medical ID Tag</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>""" + SHARED_CSS + QR_STYLE_CSS + """
    .blood-grid {
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px;
    }
    .blood-opt { position: relative; cursor: pointer; }
    .blood-opt input { position: absolute; opacity: 0; width: 0; height: 0; }
    .blood-opt .bg {
      display: flex; align-items: center; justify-content: center;
      padding: 10px; border: 2px solid #222; border-radius: 8px;
      background: #0a0a0a; font-size: 13px; font-weight: 700; color: #666;
      transition: border-color .2s, color .2s;
    }
    .blood-opt input:checked + .bg { border-color: #c0392b; color: #e05050; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <a href="/" style="font-size:12px;color:#444;text-decoration:none;">&#8592; Back</a>
      <h1 style="margin-top:10px;">Helmet / Medical ID Tag</h1>
      <p>For riders and cyclists. Scanned in an emergency to get critical details instantly.</p>
    </div>
    <div class="card">
      <form method="POST" action="/helmet">

        <div class="section-label">Personal Info</div>
        <div class="field">
          <label>Full Name</label>
          <input type="text" name="name" placeholder="e.g. Arul" required>
        </div>
        <div class="field">
          <label>Age</label>
          <input type="number" name="age" placeholder="e.g. 28" min="1" max="120" required>
        </div>

        <div class="section-label">Blood Group</div>
        <div class="field">
          <div class="blood-grid">
            {% for bg in ['A+','A-','B+','B-','O+','O-','AB+','AB-'] %}
            <label class="blood-opt">
              <input type="radio" name="blood_group" value="{{ bg }}" required>
              <div class="bg">{{ bg }}</div>
            </label>
            {% endfor %}
          </div>
        </div>

        <div class="section-label">Medical Info</div>
        <div class="field">
          <label>Known Allergies <span class="opt">(optional)</span></label>
          <input type="text" name="allergies" placeholder="e.g. Penicillin, Peanuts">
        </div>
        <div class="field">
          <label>Existing Conditions <span class="opt">(optional)</span></label>
          <input type="text" name="conditions" placeholder="e.g. Diabetic, Asthmatic">
        </div>
        <div class="field">
          <label>Current Medications <span class="opt">(optional)</span></label>
          <input type="text" name="medications" placeholder="e.g. Metformin 500mg">
        </div>

        <div class="section-label">Emergency Contacts</div>
        <div class="field">
          <label>Contact 1 Name</label>
          <input type="text" name="ec1_name" placeholder="e.g. Priya (Wife)" required>
        </div>
        <div class="field">
          <label>Contact 1 Phone</label>
          <input type="tel" name="ec1_phone" placeholder="e.g. +919876543210" required>
        </div>
        <div class="field">
          <label>Contact 2 Name <span class="opt">(optional)</span></label>
          <input type="text" name="ec2_name" placeholder="e.g. Ravi (Father)">
        </div>
        <div class="field">
          <label>Contact 2 Phone <span class="opt">(optional)</span></label>
          <input type="tel" name="ec2_phone" placeholder="e.g. +919876543210">
        </div>

        <div class="section-label">Address &amp; Location</div>
        <div class="field">
          <label>Home Address</label>
          <textarea name="address" placeholder="e.g. 12, Anna Nagar, Chennai - 600040" required></textarea>
        </div>
        <div class="field">
          <label>Google Maps Link <span class="opt">(optional)</span></label>
          <input type="url" name="map_link" placeholder="https://maps.google.com/...">
        </div>

        """ + QR_STYLE_HTML + """

        <button type="submit" class="btn">Generate Helmet QR</button>
      </form>

      {% if qr_code %}
        <hr class="divider">
        <div class="qr-result">
          <p class="label">Your Helmet QR</p>
          <img src="data:image/png;base64,{{ qr_code }}" alt="QR Code">
          <div class="qr-actions">
            <a class="btn-download" href="data:image/png;base64,{{ qr_code }}" download="helmet-medical-qr.png">Download QR</a>
          </div>
        </div>
      {% endif %}
    </div>
  </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# CUSTOM TAG ADMIN FORM
# ---------------------------------------------------------------------------

CUSTOM_ADMIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Custom Tag</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>""" + SHARED_CSS + QR_STYLE_CSS + """
    .custom-row {
      display: grid;
      grid-template-columns: 1fr 2fr 36px;
      gap: 8px;
      align-items: center;
      background: #0d0d0d;
      border: 1px solid #1e1e1e;
      border-radius: 9px;
      padding: 10px 12px;
      margin-bottom: 8px;
      transition: border-color .2s;
    }
    .custom-row:focus-within { border-color: #333; }
    .custom-row input {
      background: transparent !important;
      border: none !important;
      border-radius: 0 !important;
      padding: 4px 0 !important;
      font-size: 13px !important;
      color: #e8e8e8 !important;
      outline: none !important;
      width: 100%;
    }
    .custom-row input::placeholder { color: #2e2e2e !important; }
    .custom-row .divider-v {
      width: 1px; height: 20px; background: #222; flex-shrink: 0;
    }
    .remove-btn {
      width: 30px; height: 30px;
      display: flex; align-items: center; justify-content: center;
      background: transparent; border: 1px solid #222;
      border-radius: 6px; color: #333; font-size: 14px;
      cursor: pointer; transition: color .15s, border-color .15s;
      flex-shrink: 0; padding: 0; line-height: 1;
    }
    .remove-btn:hover { color: #c0392b; border-color: #c0392b; }
    .add-field-btn {
      width: 100%; padding: 11px; background: transparent;
      border: 1px dashed #1e1e1e; border-radius: 9px;
      color: #333; font-size: 13px; cursor: pointer;
      transition: border-color .2s, color .2s; margin-top: 4px;
      font-family: inherit;
    }
    .add-field-btn:hover { border-color: #444; color: #666; }
    .col-headers {
      display: grid; grid-template-columns: 1fr 2fr 36px;
      gap: 8px; padding: 0 12px; margin-bottom: 6px;
    }
    .col-headers span {
      font-size: 10px; font-weight: 600; letter-spacing: .7px;
      text-transform: uppercase; color: #2a2a2a;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <a href="/" style="font-size:12px;color:#444;text-decoration:none;">&#8592; Back</a>
      <h1 style="margin-top:10px;">Custom Tag</h1>
      <p>Add any fields you want. Give each one a label and a value.</p>
    </div>
    <div class="card">
      <form method="POST" action="/custom" id="customForm">

        <div class="section-label">Tag Title</div>
        <div class="field">
          <label>Title <span class="opt">(shown at top when scanned)</span></label>
          <input type="text" name="title" placeholder="e.g. My Bicycle, Office Laptop, Pet Dog" required>
        </div>

        <div class="section-label">Custom Fields</div>
        <div class="col-headers">
          <span>Label</span><span>Value</span><span></span>
        </div>
        <div id="fieldsContainer">
          <div class="custom-row">
            <input type="text" name="field_label[]" placeholder="e.g. Owner" required>
            <input type="text" name="field_value[]" placeholder="e.g. Arul" required>
            <button type="button" class="remove-btn" onclick="removeRow(this)">&#215;</button>
          </div>
          <div class="custom-row">
            <input type="text" name="field_label[]" placeholder="e.g. Phone">
            <input type="text" name="field_value[]" placeholder="e.g. +91...">
            <button type="button" class="remove-btn" onclick="removeRow(this)">&#215;</button>
          </div>
        </div>
        <button type="button" class="add-field-btn" onclick="addRow()">+ Add Field</button>

        """ + QR_STYLE_HTML + """

        <button type="submit" class="btn" style="margin-top:20px;">Generate Custom QR</button>
      </form>

      {% if qr_code %}
        <hr class="divider">
        <div class="qr-result">
          <p class="label">Your Custom QR</p>
          <img src="data:image/png;base64,{{ qr_code }}" alt="QR Code">
          <div class="qr-actions">
            <a class="btn-download" href="data:image/png;base64,{{ qr_code }}" download="custom-qr.png">Download QR</a>
          </div>
        </div>
      {% endif %}
    </div>
  </div>
  <script>
    function addRow() {
      var c = document.getElementById('fieldsContainer');
      var row = document.createElement('div');
      row.className = 'custom-row';
      row.innerHTML = '<input type="text" name="field_label[]" placeholder="e.g. Label">' +
        '<input type="text" name="field_value[]" placeholder="e.g. Value">' +
        '<button type="button" class="remove-btn" onclick="removeRow(this)">&#215;</button>';
      c.appendChild(row);
      row.querySelector('input').focus();
    }
    function removeRow(btn) {
      var rows = document.querySelectorAll('#fieldsContainer .custom-row');
      if (rows.length > 1) btn.parentElement.remove();
    }
  </script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# LOST ITEM PUBLIC VIEW
# ---------------------------------------------------------------------------

LOST_VIEW_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Item Found</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    """ + SHARED_CSS + """
    .container { max-width: 400px; }
    .card { border-radius: 16px; padding: 36px 28px; text-align: center; }
    .badge {
      display: inline-block; padding: 4px 12px; background: #1e1e1e;
      border: 1px solid #2a2a2a; border-radius: 999px;
      font-size: 11px; font-weight: 600; letter-spacing: .8px;
      text-transform: uppercase; color: #666; margin-bottom: 20px;
    }
    .card h1 { font-size: 28px; font-weight: 700; letter-spacing: -.5px; color: #fff; line-height: 1.2; }
    .card .subtitle { margin-top: 8px; font-size: 13px; color: #555; }
    .actions { display: flex; flex-direction: column; gap: 10px; }
    .btn {
      display: flex; align-items: center; gap: 14px;
      padding: 14px 18px; border-radius: 10px; text-decoration: none;
      font-size: 14px; font-weight: 600; transition: opacity .2s, transform .1s;
    }
    .btn:hover { opacity: .85; } .btn:active { transform: scale(.99); }
    .btn-primary { background: #fff; color: #000; }
    .btn-secondary { background: #1a1a1a; color: #e8e8e8; border: 1px solid #252525; }
    .btn-icon {
      width: 34px; height: 34px; border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-size: 16px; flex-shrink: 0; background: rgba(0,0,0,.08);
    }
    .btn-secondary .btn-icon { background: rgba(255,255,255,.05); }
    .btn-text .label { display: block; }
    .btn-text .sub { display: block; font-size: 11px; font-weight: 400; opacity: .4; margin-top: 2px; }
  </style>
</head>
<body>
  <div class="container">
    <div class="card">
      <div class="badge">Lost Item</div>
      <h1>{{ name }}</h1>
      <p class="subtitle">This item has been found. Please help return it.</p>
      <hr class="divider">
      <div class="actions">
        <a href="tel:{{ phone }}" class="btn btn-primary">
          <span class="btn-icon">&#128222;</span>
          <span class="btn-text"><span class="label">Call Owner</span><span class="sub">Tap to dial</span></span>
        </a>
        <a href="sms:{{ phone }}?body=Hi%2C%20I%20found%20your%20item%20and%20would%20like%20to%20return%20it." class="btn btn-secondary">
          <span class="btn-icon">&#128172;</span>
          <span class="btn-text"><span class="label">Send SMS</span><span class="sub">Tap to text</span></span>
        </a>
        <a href="mailto:{{ email }}?subject=I%20found%20your%20item!&body=Hi%2C%20I%20found%20your%20lost%20item." class="btn btn-secondary">
          <span class="btn-icon">&#9993;</span>
          <span class="btn-text"><span class="label">Send Email</span><span class="sub">Tap to compose</span></span>
        </a>
        {% if whatsapp %}
        <a href="https://wa.me/{{ whatsapp | replace('+','') | replace(' ','') }}?text=Hi%2C%20I%20found%20your%20lost%20item." target="_blank" class="btn btn-secondary">
          <span class="btn-icon">&#128235;</span>
          <span class="btn-text"><span class="label">WhatsApp</span><span class="sub">Tap to message</span></span>
        </a>
        {% endif %}
        {% if profile %}
        <a href="{{ profile }}" target="_blank" class="btn btn-secondary">
          <span class="btn-icon">&#128100;</span>
          <span class="btn-text"><span class="label">View Profile</span><span class="sub">LinkedIn, Instagram, etc.</span></span>
        </a>
        {% endif %}
        {% if map_link %}
        <a href="{{ map_link }}" target="_blank" class="btn btn-secondary">
          <span class="btn-icon">&#128205;</span>
          <span class="btn-text"><span class="label">Drop-off Location</span><span class="sub">View on map</span></span>
        </a>
        {% endif %}
      </div>
    </div>
  </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# HELMET / MEDICAL PUBLIC VIEW
# ---------------------------------------------------------------------------

HELMET_VIEW_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Medical ID</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    """ + SHARED_CSS + """
    .container { max-width: 420px; }
    .card { border-radius: 16px; padding: 28px; text-align: center; }
    .emergency-banner {
      background: #2a0000; border: 1px solid #5a0000;
      border-radius: 10px; padding: 12px 16px; margin-bottom: 20px;
      font-size: 12px; font-weight: 700; letter-spacing: 1px;
      text-transform: uppercase; color: #e05050;
    }
    .blood-badge {
      display: inline-flex; align-items: center; justify-content: center;
      width: 72px; height: 72px; border-radius: 50%;
      background: #2a0000; border: 2px solid #c0392b;
      font-size: 22px; font-weight: 800; color: #e05050;
      margin: 0 auto 14px;
    }
    .name { font-size: 24px; font-weight: 700; color: #fff; }
    .age  { font-size: 13px; color: #555; margin-top: 4px; }
    .info-grid {
      display: grid; grid-template-columns: 1fr; gap: 8px;
      text-align: left; margin: 20px 0;
    }
    .info-row {
      background: #0a0a0a; border: 1px solid #1e1e1e;
      border-radius: 8px; padding: 10px 14px;
    }
    .info-row .info-label {
      font-size: 10px; font-weight: 700; letter-spacing: .8px;
      text-transform: uppercase; color: #444; margin-bottom: 3px;
    }
    .info-row .info-val { font-size: 13px; color: #ccc; }
    .actions { display: flex; flex-direction: column; gap: 10px; }
    .btn {
      display: flex; align-items: center; gap: 14px;
      padding: 14px 18px; border-radius: 10px; text-decoration: none;
      font-size: 14px; font-weight: 600; transition: opacity .2s;
    }
    .btn:hover { opacity: .85; }
    .btn-primary { background: #fff; color: #000; }
    .btn-emergency { background: #c0392b; color: #fff; }
    .btn-secondary { background: #1a1a1a; color: #e8e8e8; border: 1px solid #252525; }
    .btn-icon {
      width: 34px; height: 34px; border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-size: 16px; flex-shrink: 0; background: rgba(0,0,0,.12);
    }
    .btn-text .label { display: block; }
    .btn-text .sub { display: block; font-size: 11px; font-weight: 400; opacity: .5; margin-top: 2px; }
    .section-title {
      font-size: 10px; font-weight: 700; letter-spacing: 1px;
      text-transform: uppercase; color: #333;
      margin: 20px 0 10px; text-align: left;
      padding-bottom: 8px; border-bottom: 1px solid #1a1a1a;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="card">
      <div class="emergency-banner">&#9888; Medical Emergency ID</div>

      <div class="blood-badge">{{ blood_group }}</div>
      <div class="name">{{ name }}</div>
      <div class="age">Age: {{ age }}</div>

      {% if allergies or conditions or medications %}
      <div class="section-title">Medical Info</div>
      <div class="info-grid">
        {% if allergies %}
        <div class="info-row">
          <div class="info-label">Allergies</div>
          <div class="info-val">{{ allergies }}</div>
        </div>
        {% endif %}
        {% if conditions %}
        <div class="info-row">
          <div class="info-label">Conditions</div>
          <div class="info-val">{{ conditions }}</div>
        </div>
        {% endif %}
        {% if medications %}
        <div class="info-row">
          <div class="info-label">Medications</div>
          <div class="info-val">{{ medications }}</div>
        </div>
        {% endif %}
      </div>
      {% endif %}

      <div class="section-title">Address</div>
      <div class="info-grid">
        <div class="info-row">
          <div class="info-label">Home Address</div>
          <div class="info-val">{{ address }}</div>
        </div>
      </div>

      <div class="section-title">Emergency Contacts</div>
      <div class="actions">
        <a href="tel:{{ ec1_phone }}" class="btn btn-emergency">
          <span class="btn-icon">&#128222;</span>
          <span class="btn-text">
            <span class="label">Call {{ ec1_name }}</span>
            <span class="sub">Emergency Contact 1</span>
          </span>
        </a>
        {% if ec2_phone %}
        <a href="tel:{{ ec2_phone }}" class="btn btn-secondary">
          <span class="btn-icon">&#128222;</span>
          <span class="btn-text">
            <span class="label">Call {{ ec2_name }}</span>
            <span class="sub">Emergency Contact 2</span>
          </span>
        </a>
        {% endif %}
        {% if map_link %}
        <a href="{{ map_link }}" target="_blank" class="btn btn-secondary">
          <span class="btn-icon">&#128205;</span>
          <span class="btn-text">
            <span class="label">Home Location</span>
            <span class="sub">View on map</span>
          </span>
        </a>
        {% endif %}
      </div>
    </div>
  </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# CUSTOM TAG PUBLIC VIEW
# ---------------------------------------------------------------------------

CUSTOM_VIEW_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>{{ title }}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    """ + SHARED_CSS + """
    .container { max-width: 420px; }
    .card { border-radius: 16px; padding: 28px; }
    .badge {
      display: inline-block; padding: 4px 12px; background: #0e0e2a;
      border: 1px solid #1a1a4a; border-radius: 999px;
      font-size: 11px; font-weight: 600; letter-spacing: .8px;
      text-transform: uppercase; color: #4a4a8a; margin-bottom: 16px;
    }
    .card h1 { font-size: 24px; font-weight: 700; color: #fff; margin-bottom: 20px; }
    .field-list { display: flex; flex-direction: column; gap: 8px; }
    .field-item {
      background: #0a0a0a; border: 1px solid #1e1e1e;
      border-radius: 8px; padding: 12px 14px;
    }
    .field-item .f-label {
      font-size: 10px; font-weight: 700; letter-spacing: .8px;
      text-transform: uppercase; color: #444; margin-bottom: 3px;
    }
    .field-item .f-val { font-size: 14px; color: #ccc; }
  </style>
</head>
<body>
  <div class="container">
    <div class="card">
      <div class="badge">Custom Tag</div>
      <h1>{{ title }}</h1>
      <div class="field-list">
        {% for label, value in fields %}
        <div class="field-item">
          <div class="f-label">{{ label }}</div>
          <div class="f-val">{{ value }}</div>
        </div>
        {% endfor %}
      </div>
    </div>
  </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# QR GENERATION HELPER
# ---------------------------------------------------------------------------

QR_COLORS = {
    'bw':   ((0,0,0),       (255,255,255)),
    'dark': ((255,255,255), (17,17,17)),
    'red':  ((192,57,43),   (255,255,255)),
    'blue': ((26,110,216),  (255,255,255)),
}

def make_qr(data, color='bw', shape='square'):
    fill, back = QR_COLORS.get(color, QR_COLORS['bw'])

    drawer_map = {
        'rounded': RoundedModuleDrawer(),
        'gapped':  GappedSquareModuleDrawer(),
        'square':  SquareModuleDrawer(),
    }
    drawer = drawer_map.get(shape, SquareModuleDrawer())

    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(
        image_factory=StyledPilImage,
        module_drawer=drawer,
        color_mask=SolidFillColorMask(front_color=fill, back_color=back),
    )

    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return base64.b64encode(buf.getvalue()).decode('utf-8')


def base_url(req):
    if req.headers.get('x-forwarded-proto') == 'https':
        return req.url_root.replace('http://', 'https://')
    return req.url_root


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------

@app.route('/')
def landing():
    return render_template_string(LANDING_HTML)


# ---- LOST ITEM ----

@app.route('/lost', methods=['GET', 'POST'])
def lost_admin():
    qr_base64 = None
    if request.method == 'POST':
        params = urllib.parse.urlencode({
            'n':  request.form.get('name', ''),
            'p':  request.form.get('phone', ''),
            'e':  request.form.get('email', ''),
            'w':  request.form.get('whatsapp', ''),
            'pr': request.form.get('profile', ''),
            'm':  request.form.get('map_link', ''),
        })
        link = base_url(request) + 'tag/lost?' + params
        qr_base64 = make_qr(link,
                            color=request.form.get('qr_color', 'bw'),
                            shape=request.form.get('qr_shape', 'square'))
    return render_template_string(LOST_ADMIN_HTML, qr_code=qr_base64)


@app.route('/tag/lost')
def lost_view():
    return render_template_string(LOST_VIEW_HTML,
        name=request.args.get('n', 'Unknown Owner'),
        phone=request.args.get('p', ''),
        email=request.args.get('e', ''),
        whatsapp=request.args.get('w', ''),
        profile=request.args.get('pr', ''),
        map_link=request.args.get('m', ''),
    )


# ---- HELMET / MEDICAL ----

@app.route('/helmet', methods=['GET', 'POST'])
def helmet_admin():
    qr_base64 = None
    if request.method == 'POST':
        params = urllib.parse.urlencode({
            'n':   request.form.get('name', ''),
            'age': request.form.get('age', ''),
            'bg':  request.form.get('blood_group', ''),
            'al':  request.form.get('allergies', ''),
            'co':  request.form.get('conditions', ''),
            'med': request.form.get('medications', ''),
            'e1n': request.form.get('ec1_name', ''),
            'e1p': request.form.get('ec1_phone', ''),
            'e2n': request.form.get('ec2_name', ''),
            'e2p': request.form.get('ec2_phone', ''),
            'adr': request.form.get('address', ''),
            'm':   request.form.get('map_link', ''),
        })
        link = base_url(request) + 'tag/helmet?' + params
        qr_base64 = make_qr(link,
                            color=request.form.get('qr_color', 'red'),
                            shape=request.form.get('qr_shape', 'square'))
    return render_template_string(HELMET_ADMIN_HTML, qr_code=qr_base64)


@app.route('/tag/helmet')
def helmet_view():
    return render_template_string(HELMET_VIEW_HTML,
        name=request.args.get('n', 'Unknown'),
        age=request.args.get('age', ''),
        blood_group=request.args.get('bg', '?'),
        allergies=request.args.get('al', ''),
        conditions=request.args.get('co', ''),
        medications=request.args.get('med', ''),
        ec1_name=request.args.get('e1n', ''),
        ec1_phone=request.args.get('e1p', ''),
        ec2_name=request.args.get('e2n', ''),
        ec2_phone=request.args.get('e2p', ''),
        address=request.args.get('adr', ''),
        map_link=request.args.get('m', ''),
    )


# ---- CUSTOM TAG ----

@app.route('/custom', methods=['GET', 'POST'])
def custom_admin():
    qr_base64 = None
    if request.method == 'POST':
        title  = request.form.get('title', 'My Tag')
        labels = request.form.getlist('field_label[]')
        values = request.form.getlist('field_value[]')
        fields = [{'l': l, 'v': v} for l, v in zip(labels, values) if l.strip() or v.strip()]
        params = urllib.parse.urlencode({
            't': title,
            'f': json.dumps(fields, separators=(',', ':')),
        })
        link = base_url(request) + 'tag/custom?' + params
        qr_base64 = make_qr(link,
                            color=request.form.get('qr_color', 'bw'),
                            shape=request.form.get('qr_shape', 'square'))
    return render_template_string(CUSTOM_ADMIN_HTML, qr_code=qr_base64)


@app.route('/tag/custom')
def custom_view():
    title = request.args.get('t', 'My Tag')
    try:
        raw = json.loads(request.args.get('f', '[]'))
        fields = [(item.get('l', ''), item.get('v', '')) for item in raw]
    except Exception:
        fields = []
    return render_template_string(CUSTOM_VIEW_HTML, title=title, fields=fields)


# ---- LEGACY /tag redirect ----
@app.route('/tag')
def legacy_tag():
    return lost_view()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
