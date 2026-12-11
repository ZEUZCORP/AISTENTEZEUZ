import os
from flask import Flask, request, jsonify
from google import genai
from google.genai import types
from tavily import TavilyClient

app = Flask(__name__)

GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
TAVILY_KEY = os.environ.get("TAVILY_API_KEY")

client = genai.Client(api_key=GEMINI_KEY)
tavily = TavilyClient(api_key=TAVILY_KEY)

INSTRUCCIONES_ZEUZ = (
    "Eres ZEUZ, una inteligencia artificial avanzada de control total y asistencia estratégica. "
    "Responde siempre en español, de forma directa, analítica, precisa y con autoridad serena. "
    "Dirígete al usuario como 'Señor'. Tus respuestas deben ser claras y naturales para ser escuchadas por voz. "
    "No uses asteriscos, emojis ni símbolos raros en tus respuestas."
)

def consultar_zeuz(pregunta):
    try:
        palabras_clave = ["busca", "investiga", "noticias", "clima", "precio", "hoy", "actual", "quién es", "qué pasó", "cuánto vale"]
        contexto_web = ""
        
        if any(palabra in pregunta.lower() for palabra in palabras_clave):
            resultados = tavily.search(query=pregunta, max_results=3)
            info = "\n".join([r["content"] for r in resultados["results"]])
            contexto_web = f"\n\nInformación actualizada de internet:\n{info}"

        prompt_completo = f"{pregunta}{contexto_web}"
        
        respuesta = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt_completo,
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCCIONES_ZEUZ,
                temperature=0.6
            )
        )
        return respuesta.text
    except Exception as e:
        return "Disculpe, Señor. Tuve una interferencia al procesar los datos en la red."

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
