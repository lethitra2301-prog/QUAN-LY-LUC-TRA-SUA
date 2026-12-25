import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import parseaddr


class SMTPConfigurationError(ValueError):
    pass


def send_invoice_email(recipient, invoice_code, pdf_content):
    address = parseaddr(recipient or "")[1]
    if address != recipient or "@" not in address:
        raise SMTPConfigurationError("Địa chỉ email khách hàng không hợp lệ.")

    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    if not host or not sender:
        raise SMTPConfigurationError(
            "Chưa cấu hình SMTP_HOST và SMTP_FROM trên môi trường chạy."
        )

    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError as error:
        raise SMTPConfigurationError("SMTP_PORT phải là số hợp lệ.") from error
    if not 1 <= port <= 65535:
        raise SMTPConfigurationError("SMTP_PORT nằm ngoài phạm vi hợp lệ.")

    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    if bool(username) != bool(password):
        raise SMTPConfigurationError(
            "Cần cấu hình đồng thời SMTP_USERNAME và SMTP_PASSWORD."
        )

    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower()
    if use_tls not in {"true", "false"}:
        raise SMTPConfigurationError(
            "SMTP_USE_TLS chỉ nhận giá trị true hoặc false."
        )

    message = EmailMessage()
    message["Subject"] = f"Hóa đơn {invoice_code} - Quán Lục Trà Sữa"
    message["From"] = sender
    message["To"] = address
    message.set_content(
        f"Xin chào,\n\n"
        f"Quán gửi bạn hóa đơn {invoice_code} trong tệp PDF đính kèm.\n\n"
        "Cảm ơn bạn đã mua hàng."
    )
    message.add_attachment(
        pdf_content,
        maintype="application",
        subtype="pdf",
        filename=f"{invoice_code}.pdf",
    )

    with smtplib.SMTP(host, port, timeout=20) as smtp:
        if use_tls == "true":
            smtp.starttls(context=ssl.create_default_context())
        if username:
            smtp.login(username, password)
        smtp.send_message(message)
