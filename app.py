import sqlite3
from flask import Flask, render_template_string, jsonify, request, session, redirect, url_for

app = Flask(__name__)
app.secret_key = 'super_secret_key'

def get_db_connection():
    conn = sqlite3.connect('gym.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''CREATE TABLE IF NOT EXISTS users 
                    (id INTEGER PRIMARY KEY, username TEXT UNIQUE, strength INTEGER)''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    username = session['username']
    conn = get_db_connection()
    
    # Получаем силу игрока
    user = conn.execute('SELECT strength FROM users WHERE username = ?', (username,)).fetchone()
    strength = user['strength']
    
    # Получаем ТОП-5 лидеров
    leaders = conn.execute('SELECT username, strength FROM users ORDER BY strength DESC LIMIT 5').fetchall()
    conn.close()
    
    return render_template_string(f"""
    <html>
        <head>
            <title>GYM: {username}</title>
            <style>
                body {{ text-align: center; font-family: 'Segoe UI', sans-serif; background: #1a1a1a; color: white; margin: 0; padding: 20px; }}
                .container {{ max-width: 600px; margin: auto; padding: 20px; background: #2a2a2a; border-radius: 20px; box-shadow: 0 0 20px rgba(0,0,0,0.5); }}
                .score {{ font-size: 80px; color: #00ff00; margin: 20px 0; font-weight: bold; }}
                #clickBtn {{ 
                    padding: 25px 60px; font-size: 25px; cursor: pointer; 
                    background: #ff4500; border: none; border-radius: 15px; color: white;
                    box-shadow: 0 8px #b22222; transition: 0.1s; width: 100%;
                }}
                #clickBtn:active {{ transform: translateY(4px); box-shadow: 0 2px #b22222; }}
                .leaderboard {{ margin-top: 40px; text-align: left; background: #333; padding: 15px; border-radius: 10px; }}
                .leader-item {{ display: flex; justify-content: space-between; padding: 5px 0; border-bottom: 1px solid #444; }}
                .top1 {{ color: #ffd700; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div style="margin-bottom: 20px;">Атлет: <strong>{username}</strong> | <a href="/logout" style="color: #ff4500;">Выйти</a></div>
                <h1>🏋️‍♂️ GYM CLICKER 🏋️‍♂️</h1>
                <div class="score" id="strengthVal">{strength}</div>
                <button id="clickBtn">ЖАТЬ ШТАНГУ!</button>

                <div class="leaderboard">
                    <h3 style="text-align: center; margin-top: 0;">🏆 ТАБЛИЦА ЛИДЕРОВ</h3>
                    <div id="leadersList">
                        {"".join([f'<div class="leader-item"><span>{i+1}. {l["username"]}</span> <span>{l["strength"]} 💪</span></div>' for i, l in enumerate(leaders)])}
                    </div>
                </div>
            </div>

            <script>
                document.getElementById('clickBtn').onclick = async () => {{
                    const response = await fetch('/click', {{ method: 'POST' }});
                    const data = await response.json();
                    document.getElementById('strengthVal').innerText = data.new_strength;
                    
                    // Обновляем топ без перезагрузки страницы (ленивый способ)
                    if (data.new_strength % 5 == 0) {{ location.reload(); }} 
                }};
            </script>
        </body>
    </html>
    """)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        if username and len(username) < 20:
            conn = get_db_connection()
            conn.execute('INSERT OR IGNORE INTO users (username, strength) VALUES (?, 0)', (username,))
            conn.commit()
            conn.close()
            session['username'] = username
            return redirect(url_for('index'))
    return '''
    <body style="background: #1a1a1a; color: white; text-align: center; font-family: Arial; padding-top: 100px;">
        <div style="display: inline-block; background: #2a2a2a; padding: 40px; border-radius: 20px;">
            <h1>Вход в качалку</h1>
            <form method="post">
                <input type="text" name="username" placeholder="Твой ник" required style="padding: 15px; font-size: 18px; border-radius: 10px; border: none;">
                <br><br>
                <button type="submit" style="padding: 10px 30px; font-size: 18px; cursor: pointer; background: #00ff00; border: none; border-radius: 10px;">ВОЙТИ</button>
            </form>
        </div>
    </body>
    '''

@app.route('/click', methods=['POST'])
def click():
    if 'username' in session:
        username = session['username']
        conn = get_db_connection()
        conn.execute('UPDATE users SET strength = strength + 1 WHERE username = ?', (username,))
        conn.commit()
        new_val = conn.execute('SELECT strength FROM users WHERE username = ?', (username,)).fetchone()['strength']
        conn.close()
        return jsonify(new_strength=new_val)
    return jsonify(error="Not logged in"), 401

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)