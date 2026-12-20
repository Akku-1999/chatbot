from flask import Flask, request, jsonify, render_template_string, session
from werkzeug.middleware.proxy_fix import ProxyFix
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)  # Use a fixed secret from an environment variable when deploying
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

HTML_PAGE = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Materials Ordering Chatbot</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: Arial, sans-serif; background: #f1f5f9; color: #172033; }
    .page { min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px; }
    .chat { width: 100%; max-width: 520px; height: min(720px, 90vh); min-height: 520px; background: white; border-radius: 18px; box-shadow: 0 12px 40px rgba(15,23,42,.12); display: flex; flex-direction: column; overflow: hidden; }
    .header { background: #166534; color: white; padding: 20px; }
    .header h1 { margin: 0 0 5px; font-size: 20px; }
    .header p { margin: 0; opacity: .85; font-size: 13px; }
    #messages { flex: 1; overflow-y: auto; padding: 18px; display: flex; flex-direction: column; gap: 12px; background: #f8fafc; }
    .bubble { max-width: 84%; padding: 12px 14px; border-radius: 15px; line-height: 1.45; white-space: pre-wrap; overflow-wrap: anywhere; }
    .bot { align-self: flex-start; background: #e2e8f0; border-bottom-left-radius: 4px; }
    .user { align-self: flex-end; background: #dcfce7; border-bottom-right-radius: 4px; }
    .composer { display: flex; gap: 9px; padding: 14px; border-top: 1px solid #e2e8f0; background: white; }
    #message { flex: 1; min-width: 0; border: 1px solid #cbd5e1; border-radius: 24px; padding: 12px 15px; font-size: 15px; outline: none; }
    #message:focus { border-color: #16a34a; }
    button { border: 0; border-radius: 24px; padding: 0 20px; background: #15803d; color: white; font-size: 15px; cursor: pointer; }
    button:disabled { opacity: .6; cursor: wait; }
    .note { text-align: center; color: #64748b; font-size: 11px; padding: 0 12px 10px; }
  </style>
</head>
<body>
  <main class="page">
    <section class="chat">
      <header class="header">
        <h1>Materials Ordering Chatbot</h1>
        <p>Send us your material requirements</p>
      </header>
      <div id="messages" aria-live="polite">
        <div class="bubble bot">Welcome! Send a message to get started.</div>
      </div>
      <form class="composer" id="chat-form">
        <input id="message" type="text" maxlength="2000" placeholder="Type your message..." autocomplete="off" required>
        <button id="send" type="submit">Send</button>
      </form>
      <div class="note">Please do not send passwords or sensitive personal information.</div>
    </section>
  </main>
  <script>
    const form = document.getElementById('chat-form');
    const input = document.getElementById('message');
    const messages = document.getElementById('messages');
    const sendButton = document.getElementById('send');

    function addMessage(text, who) {
      const bubble = document.createElement('div');
      bubble.className = 'bubble ' + who;
      bubble.textContent = text;
      messages.appendChild(bubble);
      messages.scrollTop = messages.scrollHeight;
    }

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      addMessage(text, 'user');
      input.value = '';
      sendButton.disabled = true;
      try {
        const response = await fetch('/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text })
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Something went wrong.');
        addMessage(data.reply, 'bot');
      } catch (error) {
        addMessage('Sorry, the message could not be sent. Please try again.', 'bot');
        console.error(error);
      } finally {
        sendButton.disabled = false;
        input.focus();
      }
    });
  </script>
</body>
</html>'''

@app.get('/')
def home():
    return render_template_string(HTML_PAGE)

@app.post('/chat')
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get('message', '')).strip()

    if not message:
        return jsonify({'error': 'Please enter a message.'}), 400
    if len(message) > 2000:
        return jsonify({'error': 'Message is too long.'}), 400

    stage = session.get('stage', 0)

    if stage == 0:
        reply = 'Hi! These are the available materials in stock.'
        session['stage'] = 1
    elif stage == 1:
        reply = 'Thank you for the order!'
        session['stage'] = 2
    else:
        reply = 'Thank you! We have received your message.'

    return jsonify({'reply': reply})

@app.post('/reset')
def reset_chat():
    session.pop('stage', None)
    return jsonify({'status': 'conversation reset'})

print('Chatbot application is ready.')