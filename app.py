import os
import re
from flask import Flask, request, render_template_string
import pickle

app = Flask(__name__)

# Model-a load pannu
with open('model.pkl', 'rb') as f:
    keywords = pickle.load(f)

# 1. AUTO DEPARTMENT
DEPARTMENT = {
    'Water': 'Water Supply Dept - TWAD Board',
    'Road': 'Public Works Dept - PWD',
    'Electricity': 'Electricity Board - TNEB',
    'Sanitation': 'Municipality - Sanitation Dept',
    'Health': 'Health Dept - PHC',
    'Education': 'Education Dept',
    'General': 'Revenue Dept - Taluk Office'
}

HTML = """
<!DOCTYPE html>
<html>
<head><title>Petition AI</title>
<style>
body { font-family: Arial; max-width: 600px; margin: 50px auto; padding: 20px; background: #f0f2f5; }
.box { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px #ccc; }
textarea { width: 100%; height: 100px; padding: 10px; margin: 10px 0; }
button { background: #1877f2; color: white; padding: 12px 25px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; }
.result { background: #e7f3ff; padding: 15px; border-radius: 8px; margin-top: 20px; }
.fakebox { background: #ffe7e7; padding: 15px; border-radius: 8px; margin-top: 20px; }
</style>
</head>
<body>
<div class="box">
<h2>📝 Petition AI - Auto Classification</h2>
<form method="POST">
<textarea name="petition" placeholder="Unga petition-a inga type pannunga... Ex: No drinking water for 5 days" required>{{ text }}</textarea>
<button type="submit">Check Petition</button>
</form>
{% if result %}
{% if result[5] %}
<div class="fakebox">
<h3>⚠️ Fake / Invalid Petition</h3>
<p>{{ result[6] }}</p>
<p>Please write a real petition clearly.</p>
</div>
{% else %}
<div class="result">
<h3>Result:</h3>
<p><b>Category:</b> {{ result[0] }}</p>
<p><b>Priority:</b> {{ result[1] }}</p>
<p><b>Department:</b> {{ result[2] }}</p>
<p><b>Urgency:</b> {{ result[3] }}</p>
<p><b>Sentiment:</b> {{ result[4] }}</p>
<p>✅ Valid Petition</p>
</div>
{% endif %}
{% endif %}
</div>
</body>
</html>
"""

def predict(text):
    # 4. FAKE CHECK - mudhalla idhu
    t = text.strip().lower()
    if len(t) < 10:
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Too short - Please explain clearly"
    vowels = sum(1 for c in t if c in 'aeiou')
    if vowels < 2:
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Gibberish / Invalid text"
    if re.search(r'(.)\1{4,}', t):
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Spam / Repeated characters"
    if t in ['asdf', 'test', 'hello', 'xyz', '12345', 'hi', 'hello hi']:
        return "General", "Low", DEPARTMENT['General'], "LOW 🟢", "Neutral 😐", True, "Test / Fake petition"

    # Pazhaya Category logic - adhe maari
    text_low = text.lower()
    category = "General"
    for cat, words in keywords.items():
        for w in words:
            if w in text_low:
                category = cat
                break
        if category != "General":
            break

    # Pazhaya Priority logic - adhe maari
    if any(w in text_low for w in ['no', 'not', '5 days', 'accident', 'urgent', 'attacking', 'overflowing', 'damaged']):
        priority = "High"
    elif any(w in text_low for w in ['leakage', 'blocked', 'not collected', 'pending']):
        priority = "Medium"
    else:
        priority = "Low"

    # 2. URGENCY
    days = re.findall(r'(\d+)\s*days?', text_low)
    day_num = int(days[0]) if days else 0
    if any(w in text_low for w in ['emergency', 'urgent', 'accident', 'danger', 'dying', 'critical']) or day_num >= 7:
        urgency = "CRITICAL 🔴"
    elif day_num >= 3 or 'no ' in text_low:
        urgency = "HIGH 🟠"
    elif day_num >= 1:
        urgency = "MEDIUM 🟡"
    else:
        urgency = "LOW 🟢"

    # 3. SENTIMENT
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
    if request.method == 'POST':
        text = request.form['petition']
        result = predict(text)
    return render_template_string(HTML, result=result, text=text)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)