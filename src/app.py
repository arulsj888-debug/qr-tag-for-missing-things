import io
import base64
import urllib.parse
import qrcode
from flask import Flask, request, render_template_string

app = Flask(__name__)

# --- 1. ADMIN PANEL (For you to generate the stickers) ---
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

    .container {
      width: 100%;
      max-width: 520px;
    }

    .header {
      margin-bottom: 32px;
    }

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

    .field {
      margin-bottom: 16px;
    }

    .field label {
      display: block;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.8px;
      text-transform: uppercase;
      color: #555;
      margin-bottom: 6px;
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

    .field input:focus {
      border-color: #555;
    }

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

    .qr-result {
      text-align: center;
    }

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

    .qr-url {
      margin-top: 16px;
      padding: 12px 14px;
      background: #0a0a0a;
      border: 1px solid #1e1e1e;
      border-radius: 8px;
      font-size: 11px;
      color: #444;
      word-break: break-all;
      text-align: left;
      line-height: 1.6;
    }

    .qr-actions {
      margin-top: 16px;
    }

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
        <div class="field">
          <label>Owner Name</label>
          <input type="text" name="name" placeholder="e.g. xyz" required>
        </div>
        <div class="field">
          <label>Phone Number</label>
          <input type="text" name="phone" placeholder="e.g. +911234567890" required>
        </div>
        <div class="field">
          <label>Email Address</label>
          <input type="email" name="email" placeholder="e.g. xyz@email.com" required>
        </div>
        <div class="field">
          <label>Drop-off Location URL <span style="color:#333;font-weight:400;text-transform:none;letter-spacing:0">(optional)</span></label>
          <input type="url" name="map_link" placeholder="https://...">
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

# --- 2. PUBLIC VIEW PAGE (What the stranger sees when they scan) ---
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

    .container {
      width: 100%;
      max-width: 400px;
    }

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

    .btn {
      display: block;
      padding: 14px 20px;
      border-radius: 9px;
      text-decoration: none;
      font-size: 14px;
      font-weight: 600;
      letter-spacing: 0.2px;
      transition: opacity 0.2s, transform 0.1s;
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
      border: 1px solid #2a2a2a;
    }

    .btn .meta {
      display: block;
      font-size: 11px;
      font-weight: 400;
      color: #888;
      margin-top: 2px;
    }

    .btn-primary .meta { color: #555; }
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
          Call Owner
          <span class="meta">{{ phone }}</span>
        </a>

        <a href="mailto:{{ email }}?subject=I found your item!" class="btn btn-secondary">
          Send Email
          <span class="meta">{{ email }}</span>
        </a>

        {% if map_link %}
        <a href="{{ map_link }}" target="_blank" class="btn btn-secondary">
          Drop-off Location
          <span class="meta">View on map</span>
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
        name = request.form.get('name', '')
        phone = request.form.get('phone', '')
        email = request.form.get('email', '')
        map_link = request.form.get('map_link', '')
        
        # MAGIC HAPPENS HERE: We pack all the data into the URL itself!
        # Example: your-site.com/tag?n=Arul&p=98765&e=arul@mail.com&m=maps.google.com/...
        params = urllib.parse.urlencode({
            'n': name,
            'p': phone,
            'e': email,
            'm': map_link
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
    # MAGIC READS HERE: The server reads the data straight out of the URL
    name = request.args.get('n', 'Unknown Owner')
    phone = request.args.get('p', '')
    email = request.args.get('e', '')
    map_link = request.args.get('m', '')
    
    return render_template_string(VIEW_HTML, name=name, phone=phone, email=email, map_link=map_link)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)