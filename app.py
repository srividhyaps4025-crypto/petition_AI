import os
from flask import Flask, request, render_template_string
import pickle

app = Flask(__name__)

# Model-a load pannu
with open('model.pkl', 'rb') as f:
    keywords = pickle.load(f)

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
</style>
</head>
<body>
<div class="box">
<h2>📝 Petition AI - Auto Classification</h2>
<form method="POST">
<textarea name="petition" placeholder="Unga petition-a inga type pannunga... Ex: No drinking water for 5 days" required>{{ text }}</textarea><br>
<button type="submit">Check Petition</button>
</form>
{% if result %}
<div class="result">
<h3>Result:</h3>
<p><b>Category:</b> {{ result[0] }}</p>
<p><b>Priority:</b> {{ result[1] }}</p>
</div>
{% endif %}
</div>
</body>
</html>
"""

def predict(text):
    text_low = text.lower()
    category = "General"
    for cat, words in keywords.items():
        for w in words:
            if w in text_low:
                category = cat
                break
        if category != "General":
            break

    # Priority check
    if any(w in text_low for w in ['no ', 'not', '5 days', 'accident', 'urgent', 'attacking', 'overflowing', 'damaged']):
        priority = "High"
    elif any(w in text_low for w in ['leakage', 'blocked', 'not collected', 'pending']):
        priority = "Medium"
    else:
        priority = "Low"
    return category, priority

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