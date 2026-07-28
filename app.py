from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import telebot
import os



# =========================
# CONFIGURAZIONE FLASK
# =========================

app = Flask(__name__)

CORS(
    app,
    resources={
        r"/*": {
            "origins": "*"
        }
    }
)



# =========================
# TELEGRAM BOT
# =========================

TOKEN = os.environ.get("TOKEN_BOT")

CHAT_ID = os.environ.get("CHAT_ID")



if TOKEN:
    bot = telebot.TeleBot(TOKEN)
else:
    bot = None





# =========================
# DATABASE
# =========================

def crea_database():

    conn = sqlite3.connect(
        "prenotazioni.db"
    )

    cursor = conn.cursor()


    cursor.execute("""
    CREATE TABLE IF NOT EXISTS prenotazioni(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        nome TEXT NOT NULL,

        servizio TEXT NOT NULL,

        data TEXT NOT NULL,

        ora TEXT NOT NULL

    )
    """)


    conn.commit()

    conn.close()



crea_database()







# =========================
# PAGINA TEST
# =========================

@app.route("/")
def home():

    return "💈 Kingiale Barber Server Online 🐗👑"







# =========================
# PRENOTAZIONE
# =========================

@app.route("/prenota", methods=["POST"])
def prenota():

    dati = request.json


    try:

        nome = dati["nome"]

        servizio = dati["servizio"]

        data = dati["data"]

        ora = dati["ora"]


    except:

        return jsonify({

            "success": False,

            "messaggio":
            "Dati mancanti"

        })






    conn = sqlite3.connect(
        "prenotazioni.db"
    )

    cursor = conn.cursor()





    # CONTROLLO ORARIO OCCUPATO

    cursor.execute("""

        SELECT *

        FROM prenotazioni

        WHERE data=? AND ora=?

    """,
    (
        data,
        ora
    ))



    occupato = cursor.fetchone()



    if occupato:


        conn.close()


        return jsonify({

            "success": False,

            "messaggio":
            "❌ Questo orario è già prenotato"

        })







    # SALVATAGGIO

    cursor.execute("""

        INSERT INTO prenotazioni

        (
        nome,
        servizio,
        data,
        ora
        )

        VALUES (?,?,?,?)

    """,
    (
        nome,
        servizio,
        data,
        ora
    ))



    conn.commit()

    conn.close()







    # =========================
    # TELEGRAM
    # =========================

    messaggio = f"""

💈 NUOVA PRENOTAZIONE

🐗 KINGIALE BARBER 👑


👤 Cliente:
{nome}


✂️ Servizio:
{servizio}


📅 Data:
{data}


⏰ Ora:
{ora}

"""



    if bot and CHAT_ID:


        try:

            bot.send_message(
                CHAT_ID,
                messaggio
            )


            print(
                "✅ Messaggio Telegram inviato"
            )


        except Exception as errore:


            print(
                "❌ Errore Telegram:",
                errore
            )


    else:

        print(
            "⚠️ Telegram non configurato"
        )







    return jsonify({

        "success": True,

        "messaggio":
        "✅ Prenotazione confermata"

    })









# =========================
# LISTA PRENOTAZIONI
# =========================

@app.route("/prenotazioni")
def lista_prenotazioni():


    conn = sqlite3.connect(
        "prenotazioni.db"
    )

    cursor = conn.cursor()



    cursor.execute("""

        SELECT *

        FROM prenotazioni

        ORDER BY data, ora

    """)



    dati = cursor.fetchall()


    conn.close()



    return jsonify(dati)








# =========================
# AVVIO SERVER
# =========================

if __name__ == "__main__":


    print(
        "💈 Kingiale Barber Server Online 🐗👑"
    )


    port = int(
        os.environ.get(
            "PORT",
            5000
        )
    )


    app.run(

        host="0.0.0.0",

        port=port

    )