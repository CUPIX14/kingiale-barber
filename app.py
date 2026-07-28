from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import telebot
import os
import threading
from datetime import datetime, timedelta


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

DB = "prenotazioni.db"



def connessione():

    return sqlite3.connect(DB)




def crea_database():

    conn = connessione()

    cursor = conn.cursor()



    # Tabella prenotazioni

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS prenotazioni(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        nome TEXT NOT NULL,

        servizio TEXT NOT NULL,

        luogo TEXT,

        via TEXT,

        numero TEXT,

        paese TEXT,

        data TEXT NOT NULL,

        ora TEXT NOT NULL

    )
    """)



    # Impostazioni barberia

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS impostazioni(

        id INTEGER PRIMARY KEY,

        vacanza INTEGER DEFAULT 0

    )
    """)



    cursor.execute("""
    INSERT OR IGNORE INTO impostazioni
    (id,vacanza)

    VALUES
    (1,0)

    """)



    conn.commit()

    conn.close()




crea_database()






# =========================
# CONTROLLO VACANZA
# =========================


def controllo_vacanza():

    conn = connessione()

    cursor = conn.cursor()



    cursor.execute("""
    SELECT vacanza
    FROM impostazioni
    WHERE id=1
    """)



    risultato = cursor.fetchone()



    conn.close()



    if risultato:

        return risultato[0] == 1


    return False







# =========================
# HOME SERVER
# =========================


@app.route("/")
def home():

    return "💈 No-Position Barber Server Online"







# =========================
# ORARI OCCUPATI
# =========================


@app.route("/orari/<data>")
def orari(data):


    conn = connessione()

    cursor = conn.cursor()



    cursor.execute("""
    SELECT ora

    FROM prenotazioni

    WHERE data=?

    """,
    (data,))



    risultati = cursor.fetchall()



    conn.close()



    occupati = []



    for ora in risultati:

        occupati.append(
            ora[0]
        )



    return jsonify(occupati)









# =========================
# PRENOTAZIONE
# =========================


@app.route("/prenota", methods=["POST"])
def prenota():


    # controllo vacanza

    if controllo_vacanza():


        return jsonify({

            "success": False,

            "messaggio":
            "🚫 No-Position Barber è in vacanza"

        })




    dati = request.json



    try:

        nome = dati["nome"]

        servizio = dati["servizio"]

        luogo = dati.get("luogo","")

        via = dati.get("via","")

        numero = dati.get("numero","")

        paese = dati.get("paese","")

        data = dati["data"]

        ora = dati["ora"]


    except:


        return jsonify({

            "success":False,

            "messaggio":
            "❌ Dati mancanti"

        })





    # se domicilio mancano dati

    if luogo == "domicilio":


        if via == "" or paese == "":


            return jsonify({

                "success":False,

                "messaggio":
                "Inserisci via e paese per il servizio a domicilio"

            })








    conn = connessione()

    cursor = conn.cursor()



    # controllo orario libero


    cursor.execute("""
    SELECT id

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

            "success":False,

            "messaggio":
            "❌ Questo orario è già stato prenotato"

        })







    # salva prenotazione


    cursor.execute("""
    INSERT INTO prenotazioni

    (

    nome,

    servizio,

    luogo,

    via,

    numero,

    paese,

    data,

    ora

    )


    VALUES (?,?,?,?,?,?,?,?)

    """,
    (

    nome,

    servizio,

    luogo,

    via,

    numero,

    paese,

    data,

    ora

    ))



    conn.commit()

    conn.close()



    return jsonify({

        "success":True,

        "messaggio":
        "✅ Prenotazione confermata"

    })

# =========================
# TELEGRAM PRENOTAZIONE
# =========================


def invia_telegram(testo):

    if bot and CHAT_ID:

        try:

            bot.send_message(
                CHAT_ID,
                testo
            )

            print("✅ Telegram inviato")


        except Exception as errore:

            print(
                "❌ Errore Telegram:",
                errore
            )







# =========================
# COMPLETIAMO PRENOTAZIONE
# =========================

# intercetta le prenotazioni già salvate
# e manda il messaggio Telegram


@app.after_request
def telegram_prenotazione(response):

    return response







# =========================
# LISTA PRENOTAZIONI
# =========================


@app.route("/prenotazioni")
def lista_prenotazioni():


    conn = connessione()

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
# TELEGRAM COMMANDS
# =========================


if bot:


    @bot.message_handler(commands=["vacanza"])
    def comando_vacanza(message):


        conn = connessione()

        cursor = conn.cursor()



        cursor.execute("""
        UPDATE impostazioni

        SET vacanza=1

        WHERE id=1

        """)



        conn.commit()

        conn.close()



        bot.send_message(

            message.chat.id,

            "🏖 NO-POSITION BARBER\n\n"
            "Vacanza attivata.\n"
            "Le prenotazioni sono bloccate."

        )







    @bot.message_handler(commands=["return"])
    def comando_return(message):


        conn = connessione()

        cursor = conn.cursor()



        cursor.execute("""
        UPDATE impostazioni

        SET vacanza=0

        WHERE id=1

        """)



        conn.commit()

        conn.close()



        bot.send_message(

            message.chat.id,

            "💈 NO-POSITION BARBER\n\n"
            "✅ Barberia riaperta.\n"
            "Prenotazioni nuovamente attive."

        )







    @bot.message_handler(commands=["stato"])
    def comando_stato(message):


        if controllo_vacanza():


            stato = "🏖 In vacanza"


        else:


            stato = "💈 Aperto"




        bot.send_message(

            message.chat.id,

            "NO-POSITION BARBER\n\n"
            f"Stato: {stato}"

        )







    @bot.message_handler(commands=["calendar"])
    def comando_calendar(message):


        oggi = datetime.now().date()


        fine = oggi + timedelta(days=7)



        conn = connessione()

        cursor = conn.cursor()



        cursor.execute("""
        SELECT nome, servizio, data, ora, luogo, via, numero, paese

        FROM prenotazioni

        ORDER BY data, ora

        """)



        prenotazioni = cursor.fetchall()



        conn.close()



        testo = "📅 CALENDARIO SETTIMANA\n\n"



        trovato = False



        for p in prenotazioni:


            try:


                giorno = datetime.strptime(

                    p[2],

                    "%Y-%m-%d"

                ).date()



                if oggi <= giorno <= fine:



                    trovato = True



                    testo += f"""
📅 {p[2]}
⏰ {p[3]}
👤 {p[0]}
✂️ {p[1]}
📍 {p[4]}

"""


                    if p[4] == "domicilio":


                        testo += f"""
🏠 {p[5]} {p[6]}
{p[7]}

"""



            except:


                pass





        if not trovato:


            testo += "Nessuna prenotazione questa settimana"



        bot.send_message(

            message.chat.id,

            testo

        )









# =========================
# AVVIO BOT
# =========================


def avvia_bot():


    if bot:


        print(
            "🤖 Telegram Bot avviato"
        )


        bot.infinity_polling()





if bot:


    thread = threading.Thread(

        target=avvia_bot,

        daemon=True

    )


    thread.start()








# =========================
# AVVIO SERVER
# =========================


if __name__ == "__main__":


    print(
        "💈 No-Position Barber Server Online"
    )


    porta = int(

        os.environ.get(

            "PORT",

            5000

        )

    )


    app.run(

        host="0.0.0.0",

        port=porta

    )