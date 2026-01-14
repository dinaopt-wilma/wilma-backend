import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from fastapi import APIRouter, HTTPException, status

from app.mail.models.mail import Mail

SMTP_SERVER = os.environ.get("SMTP_SERVER")
SMTP_PORT = os.environ.get("SMTP_PORT")
SMTP_USER = os.environ.get("SMTP_USER")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")
MAIL_TARGET_ADDRESS = os.environ.get("MAIL_TARGET_ADDRESS")

router = APIRouter(prefix='/mail', tags=['mail'])


@router.post("/send", status_code=status.HTTP_204_NO_CONTENT)
def send_email(mail: Mail):
    msg = MIMEMultipart()
    msg["From"] = mail.sender
    msg["To"] = MAIL_TARGET_ADDRESS
    msg["Subject"] = "[Wilma Webseiten Anfrage] " + mail.subject
    msg.attach(MIMEText(mail.body, "plain"))

    server = None
    try:
        server = smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT))
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(mail.sender, MAIL_TARGET_ADDRESS, msg.as_string())
    except Exception as e:
        logging.error(f"Error while trying to send an e-mail: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to send email")
    finally:
        if server:
            server.quit()
