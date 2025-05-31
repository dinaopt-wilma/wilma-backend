import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv, find_dotenv
from fastapi import APIRouter

from app.mail.models.mail import Mail

load_dotenv(find_dotenv())

SMTP_SERVER = os.environ.get("SMTP_SERVER")
SMTP_PORT = os.environ.get("SMTP_PORT")
SMTP_USER = os.environ.get("SMTP_USER")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")
MAIL_TARGET_ADDRESS = os.environ.get("MAIL_TARGET_ADDRESS")

router = APIRouter(prefix='/mail', tags=['mail'])


@router.post("/send", tags=['mail'])
def send_email(mail: Mail):
    server: smtplib.SMTP = None

    # create email
    msg = MIMEMultipart()
    msg["From"] = mail.sender
    msg["To"] = os.environ.get("Mail_Traget_Address")
    msg["Subject"] = "[Wilma Webseiten Anfrage] " + mail.subject
    msg.attach(MIMEText(mail.body, "plain"))
    try:
        # connect to SMTP-Server
        server = smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT))
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)

        # send mail
        server.sendmail(mail.sender, MAIL_TARGET_ADDRESS, msg.as_string())
        return 200
    except Exception as e:
        logging.error(f"Error while trying to send an e-mail: {e}")
        return 500
    finally:
        server.quit()
