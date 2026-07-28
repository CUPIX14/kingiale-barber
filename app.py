from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import telebot
import os
import threading
from datetime import datetime, timedelta



# =========================
# FLASK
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

    conn = sqlite3.connect(
        "prenotazioni.db"
    )

    cursor = conn.cursor()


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



    cursor.execute("""
    CREATE TABLE IF NOT EXISTS impostazioni(

        id INTEGER PRIMARY KEY,

        vacanza INTEGER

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


def in_vacanza():

    conn = sqlite3.connect(
        "prenotazioni.db"
    )

    cursor = conn.cursor()


    cursor.execute("""
    SELECT vacanza
    FROM impostazioni
    WHERE id=1
    """)


    risultato = cursor.fetchone()


    conn.close()


    return risultato[0] == 1







# =========================
# HOME
# =========================


@app.route("/")
def home():

    return "💈 No-Position Barber Server Online"









# =========================
# PRENOTAZIONE
# =========================


@app.route("/prenota", methods=["POST"])
def prenota():


    if in_vacanza():

        return jsonify({

            "success":False,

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
            "Dati mancanti"

        })







    conn = sqlite3.connect(
        "prenotazioni.db"
    )

    cursor = conn.cursor()






    # CONTROLLO ORARIO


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

            "success":False,

            "messaggio":
            "❌ Orario già occupato"

        })







    # SALVATAGGIO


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







    # TELEGRAM


    messaggio=f"""

💈 NUOVA PRENOTAZIONE

NO-POSITION BARBER


👤 Cliente:
{nome}


✂️ Servizio:
{servizio}


📍 Luogo:
{luogo}


🏠 Indirizzo:
{via} {numero}
{paese}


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
                "✅ Telegram inviato"
            )


        except Exception as e:

            print(
                "Errore Telegram:",
                e
            )





    return jsonify({

        "success":True,

        "messaggio":
        "✅ Prenotazione confermata"

    })









# =========================
# TELEGRAM COMANDI
# =========================



if bot:



    @bot.message_handler(commands=["calendar"])
    def calendar(message):


        conn=sqlite3.connect(
            "prenotazioni.db"
        )

        cursor=conn.cursor()



        oggi=datetime.now()

        fine=oggi+timedelta(days=7)



        cursor.execute("""
        SELECT nome,servizio,data,ora,luogo,paese
        FROM prenotazioni
        ORDER BY data,ora
        """)



        lista=cursor.fetchall()


        conn.close()



        testo="📅 CALENDARIO SETTIMANA\n\n"


        trovate=False



        for p in lista:


            try:

                giorno=datetime.strptime(
                    p[2],
                    "%Y-%m-%d"
                )


                if oggi.date() <= giorno.date() <= fine.date():


                    trovate=True


                    testo+=f"""

📅 {p[2]}
⏰ {p[3]}
👤 {p[0]}
✂️ {p[1]}
📍 {p[4]} {p[5]}

"""


            except:

                pass





        if not trovate:

            testo+="Nessuna prenotazione"




        bot.send_message(
            message.chat.id,
            testo
        )







    @bot.message_handler(commands=["vacanza"])
    def vacanza(message):


        conn=sqlite3.connect(
            "prenotazioni.db"
        )

        cursor=conn.cursor()


        cursor.execute("""
        UPDATE impostazioni
        SET vacanza=1
        WHERE id=1
        """)


        conn.commit()

        conn.close()



        bot.send_message(

            message.chat.id,

            "🏖 Vacanza attivata\n\nPrenotazioni bloccate."

        )







    @bot.message_handler(commands=["return"])
    def ritorno(message):


        conn=sqlite3.connect(
            "prenotazioni.db"
        )

        cursor=conn.cursor()



        cursor.execute("""
        UPDATE impostazioni
        SET vacanza=0
        WHERE id=1
        """)



        conn.commit()

        conn.close()



        bot.send_message(

            message.chat.id,

            "💈 No-Position Barber riaperto!"

        )







    @bot.message_handler(commands=["oggi"])
    def oggi(message):

        data=datetime.now().strftime("%Y-%m-%d")


        invia_giorno(
            message,
            data
        )






    @bot.message_handler(commands=["domani"])
    def domani(message):

        data=(datetime.now()+timedelta(days=1)).strftime("%Y-%m-%d")


        invia_giorno(
            message,
            data
        )








def invia_giorno(message,data):


    conn=sqlite3.connect(
        "prenotazioni.db"
    )

    cursor=conn.cursor()



    cursor.execute("""
    SELECT nome,servizio,ora
    FROM prenotazioni
    WHERE data=?
    ORDER BY ora
    """,
    (data,))



    lista=cursor.fetchall()


    conn.close()



    testo=f"📅 {data}\n\n"



    if not lista:

        testo+="Nessuna prenotazione"


    else:


        for p in lista:


            testo+=f"""

⏰ {p[2]}
👤 {p[0]}
✂️ {p[1]}

"""



    bot.send_message(
        message.chat.id,
        testo
    )








# =========================
# AVVIO
# =========================


if bot:


    threading.Thread(
        target=bot.infinity_polling,
        daemon=True
    ).start()





if __name__=="__main__":


    print(
        "💈 No-Position Barber Server Online"
    )


    port=int(
        os.environ.get(
            "PORT",
            5000
        )
    )


    app.run(

        host="0.0.0.0",

        port=port

    )