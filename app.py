import random, sqlite3, os, smtplib
from flask import Flask, render_template, request, redirect, url_for, flash, session
from disease_ai import predict_disease
from datetime import datetime, timedelta
from email.mime.text import MIMEText

app = Flask(__name__)
app.secret_key = "smartfarm2026"
EMAIL_ADDRESS = ""
EMAIL_PASSWORD = ""

def init_db():
    conn = sqlite3.connect('users.db')
    conn.execute('''CREATE TABLE IF NOT EXISTS users
    (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT, farm TEXT, crop TEXT, land TEXT, location TEXT)''')
    conn.close()
init_db()

def get_db():
    return sqlite3.connect('users.db')

def ai_decide(moisture, temp, rain, humidity, day):
    if rain > 8: return "No Irrigation - Rain Expected 🌧️", 0
    if moisture < 30: return "Heavy Irrigation 💧💧💧", 10
    if moisture < 45: return "Medium Irrigation 💧💧", 6
    if moisture < 60 and temp > 32: return "Light Irrigation 💧", 3
    return "No Irrigation - Soil is Wet ✅", 0

# --- 2. FUTURE PREDICTION + 3. PAISA HISAB ---
def get_future_risk(moisture, temp, rain, humidity):
    if rain > 5 and temp > 30 and humidity > 70:
        return {"disease": "Brown Spot", "risk": 85, "advice": "Aaj hi Neem Oil daal do, kal fail jayega!", "color": "red"}
    if humidity > 75 and moisture > 60:
        return {"disease": "Root Rot / Jad Sadna", "risk": 70, "advice": "2 din paani band rakho, mitti sukhne do!", "color": "orange"}
    if temp > 35 and moisture < 30:
        return {"disease": "Leaf Curl / Patti Mudna", "risk": 65, "advice": "Shaam ko halka paani + Mulching karo!", "color": "orange"}
    return {"disease": "Koi Bimari Nahi", "risk": 10, "advice": "Fasal safe hai, bas roz check karte raho.", "color": "green"}

def get_paisa_hisab(water, rain):
    cost_today = water * 7.5
    time_today = round(water / 6, 1)
    if rain > 5:
        saving = cost_today
        msg = f"Kal baarish hai! Aaj paani mat do, {int(saving)} Rs bach jayenge."
    else:
        saving = 0
        msg = f"Aaj paani doge toh {int(cost_today)} Rs bijli + {time_today} ghanta motor chalegi."
    return {"cost": int(cost_today), "time": time_today, "saving": int(saving), "msg": msg}

MANDI = [
    {"crop":"Wheat","price":2425,"change":"+25","market":"Meerut Mandi"},
    {"crop":"Rice (Paddy)","price":2300,"change":"+40","market":"Meerut Mandi"},
    {"crop":"Sugarcane","price":315,"change":"+5","market":"Meerut Mandi"},
    {"crop":"Maize","price":2225,"change":"-15","market":"Meerut Mandi"},
    {"crop":"Mustard","price":5650,"change":"+120","market":"Meerut Mandi"},
    {"crop":"Potato","price":1250,"change":"-50","market":"Meerut Mandi"},
]

DISEASE_DB = {
    "brown spot": {"medicine": "Mancozeb 75% WP - 2.5g per litre paani me", "pesticide": "Copper Oxychloride 50g per 15L tank", "water": "2 din paani band, soil sukhne do", "next": "7 din baad dobara spray karo"},
    "yellow leaves": {"medicine": "Urea 1% + Zinc Sulphate - 5g per litre", "pesticide": "Neem Oil 5ml per litre", "water": "Halka paani do, zyada paani mat do", "next": "5 din baad check karo"},
    "default": {"medicine": "Neem Oil 5ml per litre paani me", "pesticide": "Neem Oil / Bio Pesticide", "water": "Soil check karke hi paani do, zyada gila mat rakho", "next": "7 din baad dobara check karo"}
}

@app.route('/')
def home(): return render_template('index.html')
@app.route('/about')
def about(): return render_template('about.html')
@app.route('/how-to-use')
def how(): return render_template('how_to_use.html')
@app.route('/crops')
def crops(): return render_template('crops.html')

@app.route('/weather')
def weather():
    base = 28
    forecast=[]
    days=["Today","Tomorrow","Day 3","Day 4","Day 5","Day 6","Day 7"]
    for i,d in enumerate(days):
        temp = base + random.randint(-3,4)
        rain = random.choice([0,0,2,5,12,0,1])
        icon = "🌧️" if rain>5 else "⛅" if rain>0 else "☀️"
        forecast.append({"day":d,"temp":temp,"rain":rain,"icon":icon})
    return render_template('weather.html', forecast=forecast)

@app.route('/mandi')
def mandi(): return render_template('mandi.html', mandi=MANDI, date=datetime.now().strftime("%d %B %Y"))

@app.route('/fertilizer', methods=['GET','POST'])
def fertilizer():
    result=None
    if request.method=='POST':
        crop=request.form.get('crop'); land=float(request.form.get('land') or 1)
        data={"Wheat":{"urea":55,"dap":30,"potash":20,"cost":2100},"Rice":{"urea":70,"dap":35,"potash":25,"cost":2600},"Sugarcane":{"urea":90,"dap":40,"potash":35,"cost":3400},"Maize":{"urea":60,"dap":32,"potash":22,"cost":2300}}
        d=data.get(crop, data["Wheat"])
        result={"crop":crop,"land":land,"urea":round(d['urea']*land),"dap":round(d['dap']*land),"potash":round(d['potash']*land),"cost":round(d['cost']*land)}
    return render_template('fertilizer.html', result=result)

@app.route('/disease', methods=['GET', 'POST'])
def disease():
    result = None
    image_url = None
    if request.method == 'POST':
        if 'image' in request.files and request.files['image'].filename != '':
            file = request.files['image']
            filepath = os.path.join('static/uploads', file.filename)
            os.makedirs('static/uploads', exist_ok=True)
            file.save(filepath)
            image_url = filepath
            try:
                ai_result = predict_disease(filepath)
                dname = str(ai_result.get('disease','')).lower() if isinstance(ai_result, dict) else ""
                rec = DISEASE_DB.get("default")
                for k in DISEASE_DB:
                    if k in dname: rec = DISEASE_DB[k]; break
                if isinstance(ai_result, dict):
                    ai_result['medicine'] = rec['medicine']; ai_result['pesticide'] = rec['pesticide']; ai_result['water'] = rec['water']; ai_result['next'] = rec['next']
                result = ai_result
            except Exception as e:
                result = {"crop": "Unknown", "disease": "AI Error: " + str(e), "confidence": 0, "treatment": "Dobara try karo", "medicine": "Neem Oil", "pesticide": "Neem Oil", "water": "Paani kam do", "next": "Dobara check karo"}
        else:
            symptoms = request.form.get('symptoms','') or request.form.get('symptom','') or request.form.get('description','')
            if symptoms:
                s = symptoms.lower()
                key = "default"
                if "brown" in s or "spot" in s: key = "brown spot"
                elif "yellow" in s: key = "yellow leaves"
                rec = DISEASE_DB.get(key, DISEASE_DB["default"])
                result = {"crop": "General", "disease": f"Possible: {key.title()} - {symptoms}", "confidence": 75, "treatment": rec["medicine"], "medicine": rec["medicine"], "pesticide": rec["pesticide"], "water": rec["water"], "next": rec["next"]}
            else:
                flash('Please upload photo ya symptoms likho!')
    return render_template('disease.html', result=result, image_url=image_url)

@app.route('/sensors')
def sensors():
    history=[]; now=datetime.now(); moist=65
    for i in range(24):
        moist = max(25, min(85, moist + random.randint(-5,4)))
        history.append({"time":(now - timedelta(hours=23-i)).strftime("%I %p"),"moisture":moist,"temp":28+random.randint(-4,5),"humidity":55+random.randint(-10,15)})
    return render_template('sensors.html', history=history)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session: return redirect('/login')
    moisture=random.randint(25,70); temp=random.randint(26,38); rain=random.randint(0,12); humidity=random.randint(40,85); day=random.randint(1,90)
    action, water = ai_decide(moisture,temp,rain,humidity,day)
    risk = get_future_risk(moisture, temp, rain, humidity)
    paisa = get_paisa_hisab(water, rain)
    chart_labels=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    chart_data=[random.randint(30,70) for _ in range(7)]
    return render_template('dashboard.html', name=session.get('name'), moisture=moisture, temp=temp, rain=rain, humidity=humidity, day=day, action=action, water=water, chart_labels=chart_labels, chart_data=chart_data, risk=risk, paisa=paisa)

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method=='POST':
        try:
            conn=get_db()
            conn.execute("INSERT INTO users (name,email,password,farm,crop,land,location) VALUES (?,?,?,?,?,?,?)",(request.form.get('name',''),request.form.get('email','').strip().lower(),request.form.get('password',''),request.form.get('farm',''),request.form.get('crop',''),request.form.get('land',''),request.form.get('location','')))
            conn.commit(); conn.close()
            session['user']=request.form.get('email').strip().lower(); session['name']=request.form.get('name')
            return redirect('/dashboard')
        except Exception as e:
            print("SIGNUP ERROR:", e)
            if "UNIQUE" in str(e) or "unique" in str(e).lower():
                return render_template('signup.html', error="Email already exists! Please Login.")
            return render_template('signup.html', error=f"Error: {e}")
    return render_template('signup.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        conn=get_db(); u=conn.execute("SELECT * FROM users WHERE email=? AND password=?",(request.form['email'].strip().lower(),request.form['password'])).fetchone(); conn.close()
        if u: session['user']=u[2]; session['name']=u[1]; return redirect('/dashboard')
        return render_template('login.html', error="Wrong Email or Password!")
    return render_template('login.html')

@app.route('/profile')
def profile():
    if 'user' not in session: return redirect('/login')
    conn=get_db(); u=conn.execute("SELECT * FROM users WHERE email=?",(session['user'],)).fetchone(); conn.close()
    return render_template('profile.html', user=u)

@app.route('/logout')
def logout(): session.clear(); return redirect('/')

@app.route('/forgot-password', methods=['GET','POST'])
def forgot_password():
    if request.method=='POST':
        email = request.form.get('email','').strip().lower()
        conn=get_db(); u=conn.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone(); conn.close()
        if not u:
            return render_template('forgot_password.html', error="Email not registered! Pehle Signup karo.")
        otp = str(random.randint(100000, 999999))
        session['reset_otp']=otp; session['reset_email']=email
        print(f"OTP for {email} is: {otp}")
        if EMAIL_ADDRESS and EMAIL_PASSWORD:
            try:
                msg = MIMEText(f"Your OTP for Smart Irrigation AI is: {otp}")
                msg['Subject']="Password Reset OTP - Smart Irrigation AI"; msg['From']=EMAIL_ADDRESS; msg['To']=email
                server=smtplib.SMTP('smtp.gmail.com',587); server.starttls(); server.login(EMAIL_ADDRESS, EMAIL_PASSWORD); server.send_message(msg); server.quit()
                flash("OTP sent to your email!")
            except Exception as e:
                flash(f"Email error, Demo OTP: {otp} - {e}")
        else:
            flash(f"Demo Mode - Your OTP is: {otp}")
        return redirect(url_for('verify_otp'))
    return render_template('forgot_password.html')

@app.route('/verify-otp', methods=['GET','POST'])
def verify_otp():
    if request.method=='POST':
        if request.form.get('otp') == session.get('reset_otp'):
            return redirect(url_for('reset_password'))
        return render_template('verify_otp.html', error="Wrong OTP! Dobara try karo.")
    return render_template('verify_otp.html')

@app.route('/reset-password', methods=['GET','POST'])
def reset_password():
    if 'reset_email' not in session: return redirect(url_for('forgot_password'))
    if request.method=='POST':
        new_pass = request.form.get('password','')
        if len(new_pass) < 4: return render_template('reset_password.html', error="Password kam se kam 4 character ka rakho.")
        conn=get_db(); conn.execute("UPDATE users SET password=? WHERE email=?",(new_pass, session.get('reset_email'))); conn.commit(); conn.close()
        session.pop('reset_otp', None); session.pop('reset_email', None)
        flash("Password changed! Ab Login karo.")
        return redirect(url_for('login'))
    return render_template('reset_password.html')

@app.route('/voice')
def voice():
    return render_template('voice.html')

if __name__=='__main__': app.run(debug=True)