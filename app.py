import os
import re
import json
import requests
import csv
import random
from flask import Flask, request, render_template_string
import pickle
import pytesseract
from PIL import Image

if os.name == 'nt':
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
def read_photo_text(photo_file):
    try:
        photo_file.seek(0)
        img_bytes = photo_file.read()
        photo_file.seek(0)
        fname = getattr(photo_file, 'filename', 'photo.jpg')
        r = requests.post('https://api.ocr.space/parse/image', files={'file': (fname, img_bytes)}, data={'apikey': 'helloworld', 'language': 'tam', 'OCREngine': '2'}, timeout=60)
        data = r.json()
        if data.get('ParsedResults'):
            return data['ParsedResults'][0].get('ParsedText', '')
        return ''
    except Exception as e:
        return ''


FAST2SMS_KEY = os.environ.get("FAST2SMS_KEY", "UNGA_KEY_INGA_PODU")

app = Flask(__name__)
app.secret_key = "officer123"
OFFICER_USER = "admin"
OFFICER_PASS = "1234"

with open('model.pkl', 'rb') as f:
    keywords = pickle.load(f)
PETITIONS = []
def load_from_csv():
    if os.path.exists('petition_data.csv'):
        with open('petition_data.csv', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                PETITIONS.append(row)

load_from_csv()


DEPARTMENT = {
    'Water': 'Water Supply Dept - TWAD Board',
    'Road': 'Public Works Dept - PWD',
    'Electricity': 'Electricity Board - TNEB',
    'Sanitation': 'Municipality - Sanitation Dept',
    'Health': 'Health Dept - PHC',
    'Education': 'Education Dept',
    'General': 'Revenue Dept - Taluk Office'
}

TAMIL_WORDS = {
    'Water': ['தண்ணீர்', 'குடிநீர்', 'thanneer', 'thanni', 'kudineer'],
    'Road': ['சாலை', 'ரோடு', 'salai', 'road mosam'],
    'Electricity': ['மின்சாரம்', 'கரண்ட்', 'minsaaram', 'current illa', 'karant'],
    'Sanitation': ['குப்பை', 'kuppa', 'kuppai', 'sagkadai'],
    'Health': ['காய்ச்சல்', 'hospital', 'maruthuvam', 'kaichal'],
    'Education': ['பள்ளி', 'palli', 'school', 'teacher'],
}

HTML = """
<!DOCTYPE html>
<html>
<head><title>Petition AI</title>
<style>
body { font-family: Arial; max-width: 600px; margin: 50px auto; padding: 20px; background: #f0f2f5; }
.box { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px #ccc; }
textarea { width: 100%; height: 100px; padding: 10px; margin: 10px 0; }
input { width: 100%; padding: 12px; margin: 10px 0; }
button { background: #1877f2; color: white; padding: 12px 25px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; }
.voice { background: #25D366; margin-left: 10px; }
.result { background: #e7f3ff; padding: 15px; border-radius: 8px; margin-top: 20px; }
.fakebox { background: #ffe7e7; padding: 15px; border-radius: 8px; margin-top: 20px; }
.dupbox { background: #fff3cd; padding: 15px; border-radius: 8px; margin-top: 20px; border: 2px solid orange; }
.smsbox { background: #e6ffe6; border: 2px solid green; padding: 12px; border-radius: 8px; margin-top: 15px; }
a { color: #1877f2; text-decoration: none; font-weight: bold; }
</style>
</head>
<body>
<div class="box">
<p style="text-align:right;"><a href="/dashboard">📊 Smart Dashboard</a> | <a href="/track">📱 Track Status</a></p>
<h2>📝 Petition AI - Auto Classification</h2>
<form method="POST" enctype="multipart/form-data">
<textarea id="petitionBox" name="petition" placeholder="Unga petition-a inga type pannunga... Tamil-layum podalam! Ex: No drinking water / தண்ணீர் இல்லை" >{{ text }}</textarea>
<input type="text" name="phone" placeholder="📱 Phone Number - Ex: 9876543210" value="{{ phone }}">
<input type="file" name="photo" accept="image/*">
<button type="submit">Check Petition</button>
<button type="button" class="voice" onclick="startVoice()">🎤 voice</button>
</form>
<p id="voiceStatus" style="color:green;"></p>
{% if duplicate %}
<div class="dupbox">
<h3>⚠️ Duplicate Petition!</h3>
<p>Idhu already iruku da!</p>
<p><b>Old ID:</b> {{ duplicate.id }}</p>
<p><b>Old Petition:</b> {{ duplicate.text }}</p>
<p>Pudhusaa podadha, andha ID-a vachu track pannu!</p>
<a href="/track">📱 Track Pannu -></a>
</div>
{% elif result %}
{% if result[5] %}
<div class="fakebox">
<h3>⚠️ Fake / Invalid Petition</h3>
<p>{{ result[6] }}</p>
<p>Please write a real petition clearly.</p>
</div>
{% else %}
<div class="result">
<h3>Result:</h3>
<p><b>Petition ID:</b> {{ pet_id }}</p>
<p><b>Category:</b> {{ result[0] }}</p>
<p><b>Priority:</b> {{ result[1] }}</p>
<p><b>Department:</b> {{ result[2] }}</p>
<p><b>Urgency:</b> {{ result[3] }}</p>
<p><b>Sentiment:</b> {{ result[4] }}</p>
<p><b>Status:</b> Pending ⏳</p>
<p>✅ Valid Petition</p>
</div>

<div class="smsbox">
<h3>📱 SMS Alert Sent!</h3>
<p>Unga Petition {{ pet_id }} Valid-aanadhu. Related Dept: {{ result[2] }}</p>
</div>
{% endif %}
{% endif %}
</div>
<script>
function startVoice(){
  let Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if(!Speech){ alert("Chrome use pannunga"); return; }
  let rec = new Speech();
  rec.lang = 'ta-IN';
  document.getElementById('voiceStatus').innerText = "🎤 Kekuren... Tamil-layum pesalam...";
  rec.onresult = function(e){
    document.getElementById('petitionBox').value = e.results[0][0].transcript;
    document.getElementById('voiceStatus').innerText = "✅ Voice eduthachu!";
  };
  rec.start();
}
</script>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head><title>Smart Dashboard</title>
<style>
body { font-family: Arial; max-width: 700px; margin: 30px auto; padding: 20px; background: #f0f2f5; }
.box { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 2px 10px #ccc; }
.card { display: inline-block; width: 30%; background: #e7f3ff; padding: 15px; margin: 5px; border-radius: 8px; text-align: center; }
.card h1 { margin: 0; color: #1877f2; }
.red { background: #ffe7e7; } .red h1 { color: red; }
.green { background: #e6ffe6; } .green h1 { color: green; }
.futurebox { background: #fff3cd; border: 2px solid orange; padding: 15px; border-radius: 8px; margin-top: 15px; }
table { width: 100%; border-collapse: collapse; margin-top: 20px; }
td, th { border: 1px solid #ddd; padding: 10px; text-align: left; }
th { background: #1877f2; color: white; }
a { color: #1877f2; text-decoration: none; font-weight: bold; }
</style>
</head>
<body>
<div class="box">
<p><a href="/">⬅ Back to Home</a> | <a href="/track">📱 Track Status</a></p>
<h2>📊 Smart Dashboard</h2>
<div>
<div class="card"><h1>{{ total }}</h1><p>Total Petitions</p></div>
<div class="card red"><h1>{{ high }}</h1><p>High Priority</p></div>
<div class="card green"><h1>{{ fake }}</h1><p>Fake Petitions</p></div>
</div>
<div class="futurebox">
<h3>🔮 Future Prediction</h3>
<p><b>{{ future }}</b></p>
<p>{{ future_detail }}</p>
</div>
<h3>📈 Category Graph</h3>
<canvas id="myChart"></canvas>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
var data = {{ cats_json | safe }};
new Chart(document.getElementById('myChart'), {type: 'bar', data: {labels: Object.keys(data), datasets: [{label: 'Petitions', data: Object.values(data), backgroundColor: '#1877f2'}]}});
</script>
<h3>Category-wise Count</h3>
<table><tr><th>Category</th><th>Count</th></tr>
{% for k, v in cats.items() %}
<tr><td>{{ k }}</td><td>{{ v }}</td></tr>
{% endfor %}
</table>
<h3>Recent Petitions</h3>
<table><tr><th>ID</th><th>Petition</th><th>Category</th><th>Priority</th><th>Status</th></tr>
{% for p in recent %}
<tr><td>{{ p.id }}</td><td>{{ p.text[:50] }}</td><td>{{ p.category }}</td><td>{{ p.priority }}</td><td>{{ p.status }}</td></tr>
{% endfor %}
</table>
</div>
</body>
</html>
"""

TRACK_HTML = """
<!DOCTYPE html>
<html>
<head><title>Track Status</title>
<style>
body { font-family: Arial; max-width: 600px; margin: 50px auto; padding: 20px; background: #f0f2f5; }
.box { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px #ccc; }
input { width: 100%; padding: 12px; margin: 10px 0; }
button { background: #1877f2; color: white; padding: 12px 25px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; }
.result { background: #e7f3ff; padding: 15px; border-radius: 8px; margin-top: 20px; }
a { color: #1877f2; text-decoration: none; font-weight: bold; }
</style>
</head>
<body>
<div class="box">
<p><a href="/">⬅ Back to Home</a> | <a href="/dashboard">📊 Dashboard</a></p>
<h2>📱 Track Your Petition</h2>
<form method="POST">
<input name="pet_id" placeholder="Ex: PET-1023" value="{{ search_id }}" required>
<button type="submit">Check Status</button>
</form>
{% if found %}
<div class="result">
<p><b>ID:</b> {{ found.id }}</p>
<p><b>Petition:</b> {{ found.text }}</p>
<p><b>Category:</b> {{ found.category }}</p>
<p><b>Priority:</b> {{ found.priority }}</p>
<p><b>Status:</b> {{ found.status }}</p>
</div>
{% elif search_id %}
<p style="color:red;">❌ {{ search_id }} - Idha kandu pidika mudiyala.</p>
{% endif %}
</div>
</body>
</html>
"""
def send_sms(number, message):
    try:
        url = "https://www.fast2sms.com/dev/bulkV2"
        params = {
            "authorization": FAST2SMS_KEY,
            "sender_id": "FSTSMS",
            "message": message,
            "language": "english",
            "route": "q",
            "numbers": number
        }
        r = requests.get(url, params=params)
        print(r.text)
        return r.json()
    except Exception as e:
        print("SMS Error:", e)
        return None
def save_to_csv(petition_dict):
    file_exists = os.path.exists('petition_data.csv')
    with open('petition_data.csv', 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['id', 'text', 'category', 'priority', 'status', 'phone'])
        if not file_exists:
            writer.writeheader()
        writer.writerow(petition_dict)
    
def predict(text):
    t = text.strip().lower()
    is_tamil = any('\u0b80' <= c <= '\u0bff' for c in text)
    if not is_tamil and len(t) < 10:
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Too short - Please explain clearly"
    if not is_tamil:
        vowels = sum(1 for c in t if c in 'aeiou')
        if vowels < 2:
            return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Gibberish / Invalid text"
    if re.search(r'(.)\1{4,}', t):
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Spam / Repeated characters"
    if t in ['asdf', 'test', 'hello', 'xyz', '12345', 'hi', 'hello hi']:
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Test / Fake petition"
    fake_words = ['iphone', 'free', 'money', 'cash', 'loan', 'lottery', 'prize', 'job', 'bike venum', 'phone venum', 'veedu venum']
    civic_words = ['thanni', 'water', 'salai', 'road', 'light', 'current', 'kuppa', 'hospital', 'school', 'kuzhi', 'leak', 'blocked']

    if any(w in t for w in fake_words) and not any(w in t for w in civic_words):
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Personal demand / Fake petition - Civic problem illa"
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Test / Fake petition"
    text_low = text.lower()
    category = "General"
    for cat, words in TAMIL_WORDS.items():
        for w in words:
            if w in text_low:
                category = cat
                break
        if category != "General":
            break
    if category == "General":
        for cat, words in keywords.items():
            for w in words:
                if w in text_low:
                    category = cat
                    break
            if category != "General":
                break
    if any(w in text_low for w in ['no', 'not', '5 days', 'accident', 'urgent', 'attacking', 'overflowing', 'damaged', 'illa', 'illai', 'இல்லை']):
        priority = "High"
    elif any(w in text_low for w in ['leakage', 'blocked', 'not collected', 'pending']):
        priority = "Medium"
    else:
        priority = "Low"
    days = re.findall(r'(\d+)\s*days?', text_low)
    day_num = int(days[0]) if days else 0
    if any(w in text_low for w in ['emergency', 'urgent', 'accident', 'danger', 'dying', 'critical']) or day_num >= 7:
        urgency = "CRITICAL 🔴"
    elif day_num >= 3 or 'no ' in text_low or 'illa' in text_low or 'இல்லை' in text:
        urgency = "HIGH 🟠"
    elif day_num >= 1:
        urgency = "MEDIUM 🟡"
    else:
        urgency = "LOW 🟢"
    if any(w in text_low for w in ['angry', 'worst', 'useless', 'frustrated', 'fed up', 'no action', 'ignored', 'suffering']):
        sentiment = "Angry 😡"
    elif any(w in text_low for w in ['thank', 'good', 'great', 'happy', 'solved']):
        sentiment = "Positive 😊"
    elif any(w in text_low for w in ['please help', 'suffering', 'difficult', 'problem', 'sad', 'worried']):
        sentiment = "Worried / Sad 😟"
    else:
        sentiment = "Neutral 😐"
    department = DEPARTMENT.get(category, DEPARTMENT['General'])
    return category, priority, department, urgency, sentiment, False, ""

@app.route('/', methods=['GET', 'POST'])
def home():
    result = None
    text = ""
    pet_id = ""
    duplicate = None
    phone = ""
    sms_msg = ""
    sms_text = ""
    if request.method == 'POST':
        text = request.form['petition']
        phone = request.form.get('phone', '').strip()
        photo = request.files.get('photo')
        if photo and photo.filename != '':
                text = read_photo_text(photo)
        clean = text.strip().lower()
        for p in PETITIONS:
            if p['text'].strip().lower() == clean:
                duplicate = p
                break
        if not duplicate:
            result = predict(text)
            if not result[5]:
                pet_id = "GRV-" + str(len(PETITIONS) + 1)
                PETITIONS.append({'id': pet_id, 'text': text, 'category': result[0], 'priority': result[1], 'fake': result[5], 'status': 'Pending ⏳', 'phone': phone , 'department': result[2]})
                save_to_csv({'id': pet_id, 'text': text, 'category': result[0], 'priority': result[1], 'status': 'Pending ⏳', 'phone': phone})
                if phone:
                 sms_text = "Unga Petition " + pet_id + " received! Category: " + result[0] + ", Dept: " + result[2] + ". Track pannunga!"
                sms_msg = sms_text
                send_sms(phone, sms_text)
            else:
                sms_msg = "Phone number kudutha SMS varum!"
        else:
            pet_id = "FAKE"
        sms_msg = ""
        PETITIONS.append({'id': 'FAKE', 'text': text, 'category': 'General', 'priority': 'Medium', 'department': 'General Department', 'urgency': 'Medium', 'sentiment': 'Neutral', 'fake': True, 'status': 'Rejected', 'phone': phone})
    return render_template_string(HTML, result=result, text=text, pet_id=pet_id, duplicate=duplicate, sms_msg=sms_msg, history=PETITIONS)
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == OFFICER_USER and request.form['password'] == OFFICER_PASS:
            return '<h2>Welcome Officer! ✅</h2><a href="/">Home ku po</a> | <a href="/dashboard">Dashboard</a>'
        else:
            return '<h2>Wrong Password ❌</h2><a href="/login">Try Again</a>'
    return '''
    <div style="font-family:Arial;max-width:400px;margin:100px auto;text-align:center;">
    <h2>👮 Officer Login</h2>
    <form method="POST">
    <input name="username" placeholder="Username" style="width:100%;padding:12px;margin:10px 0;"><br>
    <input type="password" name="password" placeholder="Password" style="width:100%;padding:12px;margin:10px 0;"><br>
    <button style="padding:12px 30px;background:#1877f2;color:white;border:none;border-radius:5px;">Login</button>
    </form>
    <p>Username: admin <br> Password: 1234</p>
    </div>
    '''
@app.route('/dashboard')
def dashboard():
    total = len(PETITIONS)
    high = sum(1 for p in PETITIONS if p.get('priority') == 'High')
    fake = sum(1 for p in PETITIONS if p.get('fake') == True)
    cats = {}
    for p in PETITIONS:
        cat = p.get('category', 'Other')
        cats[cat] = cats.get(cat, 0) + 1
        recent = [
                {
            "id": p.get("id", i + 1),
            "category": p.get("category", "Other"),
            "priority": p.get("priority", "Low"),
            "status": p.get("status", "Pending"),
            "text": p.get("text", "")
        }
        for i, p in enumerate(list(reversed(PETITIONS[-5:])))
    ]
    if cats:
        top = max(cats, key=cats.get)
        future_count = cats[top] + 2
        future = "Adutha maasam " + top + " petition adhigama varum!"
        future_detail = "Ippo " + top + " - " + str(cats[top]) + " iruku. Adutha maasam " + str(future_count) + " varalam"
    else:
        future = "Innum petition illa"
        future_detail = "Petition podunga, anga dashboard-la varum"
        cats_json = json.dumps(cats)
    return render_template_string(DASHBOARD_HTML, total=total, high=high, fake=fake, cats=cats, recent=recent, future=future, future_detail=future_detail, cats_json=cats_json)
@app.route('/track', methods=['GET', 'POST'])
def track():
    found = None
    search_id = ""
    if request.method == 'POST':
        search_id = request.form['pet_id'].strip().upper()
        for p in PETITIONS:
            if isinstance(p, dict) and p.get('id') == search_id:
                found = p
                break
    return render_template_string(TRACK_HTML, found=found, search_id=search_id)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)