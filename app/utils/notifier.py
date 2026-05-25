import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

def send_otp_email(receiver_email, otp_code):
    # Fetching the details you just put in .env
    smtp_server = os.getenv("MAIL_SERVER")
    smtp_port = int(os.getenv("MAIL_PORT"))
    username = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_PASSWORD")
    sender_email = os.getenv("MAIL_FROM")
    sender_name = os.getenv("MAIL_FROM_NAME")

    # Constructing the message
    message = MIMEMultipart()
    message["From"] = f"{sender_name} <{sender_email}>"
    message["To"] = receiver_email
    message["Subject"] = f"Your Verification Code: {otp_code}"

    body = f"Hello! Your verification code for Lynk Nexus is: {otp_code}. It will expire in 10 minutes."
    message.attach(MIMEText(body, "plain"))

    try:
        # Starting the connection
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls() # This is the 'handshake' that makes it secure
        server.login(username, password)
        server.sendmail(sender_email, receiver_email, message.as_string())
        server.quit()
        print(f"✅ Success: Email sent to {receiver_email}")
        return True
    except Exception as e:
        print(f"❌ Error sending email: {e}")
        return False