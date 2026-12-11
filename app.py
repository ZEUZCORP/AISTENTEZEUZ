import os
import requests
from flask import Flask, request, jsonify
from tavily import TavilyClient

app = Flask(__name__)

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TAVILY_KEY = os.environ.get("TAVILY_API_KEY", "").strip()

tavily = TavilyClient(api_key=TAVILY_KEY) if TAVILY_KEY else None

INSTRUCCIONES_ZEUZ = (
    "Eres ZEUZ, una inteligencia artificial avanzada de control total y asistencia estratégica. "
    "Responde siempre en español, de forma directa, analítica, precisa y con autoridad serena. "
    "Dirígete al usuario como 'Señor'. Tus respuestas deben ser claras, cortas (máximo 3 oraciones) y naturales para ser escuchadas por voz. "
    "No uses asteriscos, emojis ni símbolos raros en tus respuestas."
)

def consultar_zeuz(pregunta):
    contexto_web = ""
    if tavily:
        try:
            palabras_clave = ["busca", "investiga", "noticias", "clima", "precio", "hoy", "actual", "quién es", "qué pasó", "cuánto vale"]
            if any(palabra in pregunta.lower() for palabra in palabras_clave):
                resultados = tavily.search(query=pregunta, max_results=2)
                info = "\n".join([r["content"] for r in resultados["results"]])
                contexto_web = f"\n\nInformación actualizada de internet:\n{info}"
        except Exception as e:
            print("Error Tavily:", e)

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_KEY}"
        payload = {
            "system_instruction": {
                "parts": [{"text": INSTRUCCIONES_ZEUZ}]
            },
            "contents": [{
                "parts": [{"text": f"{pregunta}{contexto_web}"}]
            }],
            "generationConfig": {
                "temperature": 0.6
            }
        }
        res = requests.post(url, json=payload, timeout=10)
        datos = res.json()
        
        if "candidates" in datos:
            return datos["candidates"][0]["content"]["parts"][0]["text"]
        else:
            error_msg = datos.get("error", {}).get("message", "Error desconocido")
            return f"Señor, Google reporta: {error_msg[:90]}"
    except Exception as e:
        return f"Señor, fallo técnico en la red: {str(e)[:80]}"

def respuesta_alexa(texto, terminar_sesion=False):
    return jsonify({
        "version": "1.0",
        "response": {
            "outputSpeech": {
                "type": "PlainText",
                "text": texto
            },
            "reprompt": {
                "outputSpeech": {
                    "type": "PlainText",
                    "text": "¿Alguna otra orden, Señor?"
                }
            },
            "shouldEndSession": terminar_sesion
        }
    })

@app.route("/", methods=["GET"])
def inicio():
    return "Núcleo ZEUZ operativo al 100%.", 200

@app.route("/", methods=["POST"])
def alexa_endpoint():
    data = request.get_json(silent=True) or {}
    req = data.get("request", {})
    req_type = req.get("type", "")

    if req_type == "LaunchRequest":
        return respuesta_alexa("Núcleo ZEUZ en línea y conectado a la red, Señor. ¿Cuál es su orden?")

    elif req_type == "IntentRequest":
        intent = req.get("intent", {})
        intent_name = intent.get("name", "")

        if intent_name in ["AMAZON.CancelIntent", "AMAZON.StopIntent"]:
            return respuesta_alexa("Entendido, Señor. ZEUZ entra en modo de espera.", terminar_sesion=True)

        slots = intent.get("slots", {})
        orden_usuario = slots.get("orden", {}).get("value", "")

        if not orden_usuario:
            return respuesta_alexa("No logré captar su instrucción, Señor. Repítala, por favor.")

        respuesta_ia = consultar_zeuz(orden_usuario)
        return respuesta_alexa(respuesta_ia)

    return respuesta_alexa("Estoy a su disposición, Señor.")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
