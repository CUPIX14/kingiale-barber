from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import telebot
import os


# =========================
# CONFIGURAZIONE SERVER
# =========================

app = Flask(__name__)

CORS(app)



# =========================
# TELEGRAM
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

    conn = sqlite3.connect("prenotazioni.db")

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
# TEST SERVER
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


    nome = dati["nome"]

    servizio = dati["servizio"]

    data = dati["data"]

    ora = dati["ora"]




    conn = sqlite3.connect("prenotazioni.db")

    cursor = conn.cursor()



    # controllo disponibilità


    cursor.execute("""
    
    SELECT *

    FROM prenotazioni

    WHERE data=? AND ora=?

    """,
    (
        data,
        ora
    ))



    esiste = cursor.fetchone()



    if esiste:


        conn.close()


        return jsonify({

            "success": False,

            "messaggio":
            "❌ Orario già occupato"

        })







    # salva prenotazione


    cursor.execute("""
    
    INSERT INTO prenotazioni

    (nome, servizio, data, ora)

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


        except Exception as errore:


            print(
                "Errore Telegram:",
                errore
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


    conn = sqlite3.connect("prenotazioni.db")

    cursor = conn.cursor()



    cursor.execute("""
    SELECT *

    FROM prenotazioni

    ORDER BY data, ora
    """)



    risultati = cursor.fetchall()


    conn.close()



    return jsonify(risultati)







# =========================
# AVVIO
# =========================


if __name__ == "__main__":


    port = int(
        os.environ.get(
            "PORT",
            5000
        )
    )


    print(
        "💈 Kingiale Barber Server Online 🐗👑"
    )


    app.run(

        host="0.0.0.0",

        port=port

    )