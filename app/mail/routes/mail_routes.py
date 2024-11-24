from fastapi import APIRouter
from pydantic import BaseModel

from app.database import get_session
from dotenv import load_dotenv, find_dotenv
import os

from app.mail.models.mail import Mail

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

router = APIRouter(prefix='/mail', tags=['mail'])

@router.post("/send", tags=['mail'])
def sendmail(mail: Mail):
    global server
    load_dotenv(find_dotenv())
    smtp_server = os.environ.get("SMTP_SERVER")  
    smtp_port = os.environ.get("SMTP_PORT")
    smtp_user = os.environ.get("SMTP_USER") 
    smtp_password = os.environ.get("SMTP_PASSWORD") 
    mail_target_address= os.environ.get("MAIL_TARGET_ADDRESS")

    # E-Mail-Objekt erstellen
    msg = MIMEMultipart()
    msg["From"] = mail.sender
    msg["To"] = os.environ.get("Mail_Traget_Address")
    msg["Subject"] = "[Wilma Webseiten Anfrage] " + mail.subject
    #msg.add_header()
    msg.attach(MIMEText(mail.body, "plain"))
    try:
        # Verbindung zum SMTP-Server herstellen und Authentifizieren
        server = smtplib.SMTP(smtp_server, int(smtp_port))
        server.starttls()  # TLS aktivieren
        server.login(smtp_user, smtp_password)

        # E-Mail senden
        server.sendmail(mail.sender, mail_target_address, msg.as_string())
        print("E-Mail wurde erfolgreich gesendet")
        return{"message": "E-Mail wurde erfolgreich gesendet!"}
    except Exception as e:
        print(f"Fehler beim Senden der E-Mail: {e}")
        return{"message": "Fehler beim Senden der E-Mail"}
    finally:
        # Verbindung beenden
        server.quit()