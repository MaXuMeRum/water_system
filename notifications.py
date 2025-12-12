"""
notifications.py - simple notification helpers.
Provides:
- send_email(subject, body, to_addrs, smtp_config)
- send_sms(to_number, message, sms_config)  # placeholder, requires Twilio or other provider
If notifications are disabled in config, functions will log and return False.
"""
import smtplib, logging
from email.message import EmailMessage

logger = logging.getLogger(__name__)

def send_email(subject, body, to_addrs, smtp_config):
    if not smtp_config or not smtp_config.get('enabled'):
        logger.info("Email disabled in configuration; skipping send_email")
        return False, "disabled"
    try:
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = smtp_config.get('username')
        msg['To'] = ','.join(to_addrs if isinstance(to_addrs, (list,tuple)) else [to_addrs])
        msg.set_content(body)
        server = smtplib.SMTP(smtp_config.get('smtp_server'), smtp_config.get('smtp_port',587), timeout=10)
        server.starttls()
        server.login(smtp_config.get('username'), smtp_config.get('password'))
        server.send_message(msg)
        server.quit()
        logger.info("Email sent to %s", to_addrs)
        return True, "sent"
    except Exception as e:
        logger.exception("Failed to send email: %s", e)
        return False, str(e)

def send_sms(to_number, message, sms_config):
    # Placeholder - implement provider-specific API (Twilio, etc.)
    if not sms_config or not sms_config.get('enabled'):
        logger.info("SMS disabled in configuration; skipping send_sms")
        return False, "disabled"
    # For privacy/security we do not implement provider credentials here.
    logger.info("Pretend-sending SMS to %s: %s", to_number, message)
    return True, "simulated"