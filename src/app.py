import io
import base64
import urllib.parse
import qrcode
from flask import Flask, request, render_template_string

app = Flask(__name__)

# --- 1. ADMIN PANEL ---
ADMIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Smart Tag Generator</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: 'Segoe UI', system-ui, sans-serif;
      background: #0a0a0a;
      color: #e8e8e8;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
    }

    .container { width: 100%; max-width: 520px; }

    .header { margin-bottom: 32px; }

    .header h1 {
      font-size: 22px;
      font-weight: 600;
      letter-spacing: -0.3px;
      color: #ffffff;
    }

    .header p {
      margin-top: 6px;
      font-size: 13px;
      color: #666;
      line-height: 1.5;
    }

    .card {
      background: #111;
      border: 1px solid #222;
      border-radius: 12px;
      padding: 28px;
    }

    .section-label {
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 1px;
      text-transform: uppercase;
      color: #333;
      margin-bottom: 14px;
      margin-top: 24px;
      padding-bottom: 8px;
      border-bottom: 1px solid #1a1a1a;
    }

    .section-label:first-child { margin-top: 0; }

    .field { margin-bottom: 14px; }

    .field label {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.8px;
      text-transform: uppercase;
      color: #555;
      margin-bottom: 6px;
    }

    .field label .opt {
      font-size: 10px;
      font-weight: 400;
      text-transform: none;
      letter-spacing: 0;
      color: #333;
    }

    .field input {
      width: 100%;
      padding: 11px 14px;
      background: #0a0a0a;
      border: 1px solid #2a2a2a;
      border-radius: 8px;
      color: #e8e8e8;
      font-size: 14px;
      outline: none;
      transition: border-color 0.2s;
    }

    .field input::placeholder { color: #3a3a3a; }
    .field input:focus { border-color: #555; }

    .btn {
      width: 100%;
      margin-top: 8px;
      padding: 13px;
      background: #ffffff;
      color: #000000;
      border: none;
      border-radius: 8px;
      font-size: 14px;
      font-weight: 600;
      letter-spacing: 0.3px;
      cursor: pointer;
      transition: background 0.2s, transform 0.1s;
    }

    .btn:hover { background: #e0e0e0; }
    .btn:active { transform: scale(0.99); }

    .divider {
      border: none;
      border-top: 1px solid #1e1e1e;
      margin: 28px 0;
    }

    .qr-result { text-align: center; }

    .qr-result p.label {
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.8px;
      text-transform: uppercase;
      color: #555;
      margin-bottom: 16px;
    }

    .qr-result img {
      border: 8px solid #fff;
      border-radius: 10px;
      max-width: 200px;
    }

    .qr-actions { margin-top: 16px; }

    .btn-download {
      display: block;
      width: 100%;
      padding: 11px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 600;
      letter-spacing: 0.2px;
      cursor: pointer;
      text-decoration: none;
      text-align: center;
      transition: opacity 0.2s, transform 0.1s;
      background: #ffffff;
      color: #000000;
    }

    .btn-download:hover { opacity: 0.85; }
    .btn-download:active { transform: scale(0.98); }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Smart Tag Generator</h1>
      <p>Owner details are encoded directly into the QR — no database required.</p>
    </div>

    <div class="card">
      <form method="POST">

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
          <label>WhatsApp Number <span class="opt">(optional — with country code)</span></label>
          <input type="tel" name="whatsapp" placeholder="e.g. +919876543210">
        </div>
        <div class="field">
          <label>Profile / Social URL <span class="opt">(optional — LinkedIn, Instagram, etc.)</span></label>
          <input type="url" name="profile" placeholder="https://linkedin.com/in/yourname">
        </div>

        <div class="section-label">Location</div>
        <div class="field">
          <label>Drop-off Location URL <span class="opt">(optional)</span></label>
          <input type="url" name="map_link" placeholder="https://maps.google.com/...">
        </div>

        <button type="submit" class="btn">Generate QR Tag</button>
      </form>

      {% if qr_code %}
        <hr class="divider">
        <div class="qr-result">
          <p class="label">Your QR Tag</p>
          <img id="qrImage" src="data:image/png;base64,{{ qr_code }}" alt="QR Code">
          <div class="qr-actions">
            <a
              class="btn-download"
              href="data:image/png;base64,{{ qr_code }}"
              download="smart-tag-qr.png"
            >Download QR</a>
          </div>
        </div>
      {% endif %}
    </div>
  </div>
</body>
</html>
"""

# --- 2. PUBLIC VIEW PAGE ---
VIEW_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Item Found</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: 'Segoe UI', system-ui, sans-serif;
      background: #0a0a0a;
      color: #e8e8e8;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
    }

    .container { width: 100%; max-width: 400px; }

    .card {
      background: #111;
      border: 1px solid #222;
      border-radius: 16px;
      padding: 36px 28px;
      text-align: center;
    }

    .badge {
      display: inline-block;
      padding: 4px 12px;
      background: #1e1e1e;
      border: 1px solid #2a2a2a;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.8px;
      text-transform: uppercase;
      color: #666;
      margin-bottom: 20px;
    }

    .card h1 {
      font-size: 28px;
      font-weight: 700;
      letter-spacing: -0.5px;
      color: #ffffff;
      line-height: 1.2;
    }

    .card .subtitle {
      margin-top: 8px;
      font-size: 13px;
      color: #555;
    }

    .divider {
      border: none;
      border-top: 1px solid #1e1e1e;
      margin: 24px 0;
    }

    .actions {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    /* Every action button — no contact details shown */
    .btn {
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 14px 18px;
      border-radius: 10px;
      text-decoration: none;
      font-size: 14px;
      font-weight: 600;
      letter-spacing: 0.1px;
      transition: opacity 0.2s, transform 0.1s;
      text-align: left;
    }

    .btn:active { transform: scale(0.99); }
    .btn:hover { opacity: 0.85; }

    .btn-primary {
      background: #ffffff;
      color: #000000;
    }

    .btn-secondary {
      background: #1a1a1a;
      color: #e8e8e8;
      border: 1px solid #252525;
    }

    /* Icon circle */
    .btn-icon {
      width: 34px;
      height: 34px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      font-size: 16px;
      background: rgba(0,0,0,0.08);
    }

    .btn-primary .btn-icon { background: rgba(0,0,0,0.07); }
    .btn-secondary .btn-icon { background: rgba(255,255,255,0.05); }

    .btn-text { flex: 1; }
    .btn-text .label { display: block; }
    .btn-text .sub {
      display: block;
      font-size: 11px;
      font-weight: 400;
      margin-top: 2px;
      opacity: 0.4;
    }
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

        <!-- Call — number hidden from display -->
        <a href="tel:{{ phone }}" class="btn btn-primary">
          <span class="btn-icon">&#128222;</span>
          <span class="btn-text">
            <span class="label">Call Owner</span>
            <span class="sub">Tap to dial</span>
          </span>
        </a>

        <!-- SMS — number hidden from display -->
        <a href="sms:{{ phone }}?body=Hi%2C%20I%20found%20your%20item%20and%20would%20like%20to%20return%20it." class="btn btn-secondary">
          <span class="btn-icon">&#128172;</span>
          <span class="btn-text">
            <span class="label">Send SMS</span>
            <span class="sub">Tap to text</span>
          </span>
        </a>

        <!-- Email — address hidden from display -->
        <a href="mailto:{{ email }}?subject=I%20found%20your%20item!&body=Hi%2C%20I%20found%20your%20lost%20item%20and%20would%20like%20to%20return%20it.%20Please%20contact%20me." class="btn btn-secondary">
          <span class="btn-icon">&#9993;</span>
          <span class="btn-text">
            <span class="label">Send Email</span>
            <span class="sub">Tap to compose</span>
          </span>
        </a>

        <!-- WhatsApp — only if provided -->
        {% if whatsapp %}
        <a href="https://wa.me/{{ whatsapp | replace('+', '') | replace(' ', '') }}?text=Hi%2C%20I%20found%20your%20lost%20item%20and%20would%20like%20to%20return%20it." target="_blank" class="btn btn-secondary">
          <span class="btn-icon">&#128235;</span>
          <span class="btn-text">
            <span class="label">WhatsApp</span>
            <span class="sub">Tap to message</span>
          </span>
        </a>
        {% endif %}

        <!-- Profile / Social — only if provided -->
        {% if profile %}
        <a href="{{ profile }}" target="_blank" class="btn btn-secondary">
          <span class="btn-icon">&#128100;</span>
          <span class="btn-text">
            <span class="label">View Profile</span>
            <span class="sub">LinkedIn, Instagram, etc.</span>
          </span>
        </a>
        {% endif %}

        <!-- Drop-off location — only if provided -->
        {% if map_link %}
        <a href="{{ map_link }}" target="_blank" class="btn btn-secondary">
          <span class="btn-icon">&#128205;</span>
          <span class="btn-text">
            <span class="label">Drop-off Location</span>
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

# --- ROUTES ---

@app.route('/', methods=['GET', 'POST'])
def admin():
    qr_base64 = None
    full_link = None

    if request.method == 'POST':
        name     = request.form.get('name', '')
        phone    = request.form.get('phone', '')
        email    = request.form.get('email', '')
        whatsapp = request.form.get('whatsapp', '')
        profile  = request.form.get('profile', '')
        map_link = request.form.get('map_link', '')

        params = urllib.parse.urlencode({
            'n': name,
            'p': phone,
            'e': email,
            'w': whatsapp,
            'pr': profile,
            'm': map_link,
        })

        # Force https when running behind a proxy (e.g. Vercel)
        base = request.url_root.replace('http://', 'https://') if request.headers.get('x-forwarded-proto') == 'https' else request.url_root
        full_link = base + 'tag?' + params

        # Generate QR Code
        qr = qrcode.QRCode(version=3, box_size=10, border=4)
        qr.add_data(full_link)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        buf = io.BytesIO()
        img.save(buf, format='PNG')
        qr_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')

    return render_template_string(ADMIN_HTML, qr_code=qr_base64, link=full_link)


@app.route('/tag', methods=['GET'])
def view_tag():
    name     = request.args.get('n', 'Unknown Owner')
    phone    = request.args.get('p', '')
    email    = request.args.get('e', '')
    whatsapp = request.args.get('w', '')
    profile  = request.args.get('pr', '')
    map_link = request.args.get('m', '')

    return render_template_string(
        VIEW_HTML,
        name=name,
        phone=phone,
        email=email,
        whatsapp=whatsapp,
        profile=profile,
        map_link=map_link,
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
