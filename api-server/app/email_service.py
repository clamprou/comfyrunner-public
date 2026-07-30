"""Email service for sending confirmation emails via Resend."""
import html
import resend
from app.config import settings
from typing import Optional


def send_confirmation_email(email: str, token: str, confirmation_url: str) -> None:
    """
    Send email confirmation email via Resend.
    
    Args:
        email: Recipient email address
        token: Email verification token
        confirmation_url: Full URL to confirmation page with token
    """
    try:
        # Set API key for Resend
        resend.api_key = settings.resend_api_key
        
        subject = "Confirm Your Email Address - ComfyRunner"
        
        # HTML email content
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Confirm Your Email</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background-color: #1f2937; padding: 20px; text-align: center; border-radius: 8px 8px 0 0;">
                <h1 style="color: #ffffff; margin: 0 0 5px 0; font-size: 24px;">ComfyRunner</h1>
                <p style="color: #9ca3af; margin: 0; font-size: 14px;">by Brousla</p>
            </div>
            <div style="background-color: #f9fafb; padding: 30px; border-radius: 0 0 8px 8px;">
                <h2 style="color: #111827; margin-top: 0;">Confirm Your Email Address</h2>
                <p style="color: #4b5563;">Thank you for registering with ComfyRunner! Please confirm your email address by clicking the button below:</p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{confirmation_url}" 
                       style="display: inline-block; background-color: #2563eb; color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: bold;">
                        Confirm Email Address
                    </a>
                </div>
                <p style="color: #4b5563; font-size: 14px;">Or copy and paste this link into your browser:</p>
                <p style="color: #2563eb; font-size: 12px; word-break: break-all; background-color: #e5e7eb; padding: 10px; border-radius: 4px;">
                    {confirmation_url}
                </p>
                <p style="color: #6b7280; font-size: 12px; margin-top: 30px;">
                    This confirmation link will expire in 24 hours. If you didn't create an account with ComfyRunner, please ignore this email.
                </p>
            </div>
        </body>
        </html>
        """
        
        # Plain text fallback
        text_content = f"""
        Confirm Your Email Address - ComfyRunner
        (by Brousla)
        
        Thank you for registering with ComfyRunner! Please confirm your email address by visiting the following link:
        
        {confirmation_url}
        
        This confirmation link will expire in 24 hours. If you didn't create an account with ComfyRunner, please ignore this email.
        """
        
        # Send email via Resend
        params = {
            "from": f"{settings.email_from_name} <{settings.email_from_address}>",
            "to": [email],
            "subject": subject,
            "html": html_content,
            "text": text_content,
        }
        
        # Use the emails module from resend
        from resend.emails._emails import Emails
        emails = Emails()
        response = emails.send(params)
        
        # Resend returns a dict with 'id' on success, or raises an exception on error
        if not response or 'id' not in response:
            raise Exception("Resend API returned an invalid response")
            
    except Exception as e:
        # Log error but don't expose Resend details to user
        print(f"Error sending confirmation email: {e}")
        raise Exception("Failed to send confirmation email. Please try again later.")


def send_account_deletion_confirmation_email(email: str) -> None:
    """
    Send account deletion confirmation email via Resend.
    
    Args:
        email: Recipient email address
    """
    try:
        # Set API key for Resend
        resend.api_key = settings.resend_api_key
        
        subject = "Your Account Has Been Deleted - ComfyRunner"
        
        # HTML email content
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Account Deleted</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background-color: #1f2937; padding: 20px; text-align: center; border-radius: 8px 8px 0 0;">
                <h1 style="color: #ffffff; margin: 0 0 5px 0; font-size: 24px;">ComfyRunner</h1>
                <p style="color: #9ca3af; margin: 0; font-size: 14px;">by Brousla</p>
            </div>
            <div style="background-color: #f9fafb; padding: 30px; border-radius: 0 0 8px 8px;">
                <h2 style="color: #111827; margin-top: 0;">Account Deletion Confirmation</h2>
                <p style="color: #4b5563;">Your ComfyRunner account has been successfully deleted.</p>
                <p style="color: #4b5563;">All of your personal data has been anonymized and your active subscriptions have been cancelled.</p>
                <p style="color: #6b7280; font-size: 14px; margin-top: 30px;">
                    If you did not request this deletion, please contact our support team immediately.
                </p>
                <p style="color: #6b7280; font-size: 12px; margin-top: 30px;">
                    Thank you for using ComfyRunner. We're sorry to see you go!
                </p>
            </div>
        </body>
        </html>
        """
        
        # Plain text fallback
        text_content = f"""
        Account Deletion Confirmation - ComfyRunner
        (by Brousla)
        
        Your ComfyRunner account has been successfully deleted.
        
        All of your personal data has been anonymized and your active subscriptions have been cancelled.
        
        If you did not request this deletion, please contact our support team immediately.
        
        Thank you for using ComfyRunner. We're sorry to see you go!
        """
        
        # Send email via Resend
        params = {
            "from": f"{settings.email_from_name} <{settings.email_from_address}>",
            "to": [email],
            "subject": subject,
            "html": html_content,
            "text": text_content,
        }
        
        # Use the emails module from resend
        from resend.emails._emails import Emails
        emails = Emails()
        response = emails.send(params)
        
        # Resend returns a dict with 'id' on success, or raises an exception on error
        if not response or 'id' not in response:
            raise Exception("Resend API returned an invalid response")
            
    except Exception as e:
        # Log error but don't fail deletion if email fails
        print(f"Error sending deletion confirmation email: {e}")


def send_feedback_notification_email(
    to_email: str,
    sender_email: str,
    message: str,
    user_id: Optional[str] = None,
) -> None:
    """
    Send a notification email to the ComfyRunner domain when new feedback is submitted.

    Args:
        to_email: Recipient (e.g. feedback@comfyrunner.com)
        sender_email: Email of the person who submitted the feedback
        message: Feedback message content
        user_id: Optional user ID if the sender was logged in
    """
    try:
        resend.api_key = settings.resend_api_key

        subject = "ComfyRunner Desktop – New Feedback"

        user_info = f" (user_id: {user_id})" if user_id else " (anonymous)"
        safe_email = html.escape(sender_email)
        safe_message = html.escape(message)

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>New Feedback</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background-color: #1f2937; padding: 20px; text-align: center; border-radius: 8px 8px 0 0;">
                <h1 style="color: #ffffff; margin: 0 0 5px 0; font-size: 24px;">ComfyRunner</h1>
                <p style="color: #9ca3af; margin: 0; font-size: 14px;">New feedback from desktop app</p>
            </div>
            <div style="background-color: #f9fafb; padding: 30px; border-radius: 0 0 8px 8px;">
                <p style="color: #4b5563;"><strong>From:</strong> {safe_email}{user_info}</p>
                <h2 style="color: #111827; margin-top: 20px;">Message</h2>
                <p style="color: #4b5563; white-space: pre-wrap;">{safe_message}</p>
            </div>
        </body>
        </html>
        """

        text_content = f"""
        ComfyRunner Desktop – New Feedback

        From: {sender_email}{user_info}

        Message:
        {message}
        """

        params = {
            "from": f"{settings.email_from_name} <{settings.email_from_address}>",
            "to": [to_email],
            "subject": subject,
            "html": html_content,
            "text": text_content,
        }

        from resend.emails._emails import Emails
        emails = Emails()
        response = emails.send(params)

        if not response or "id" not in response:
            raise Exception("Resend API returned an invalid response")

    except Exception as e:
        print(f"Error sending feedback notification email: {e}")
        raise Exception("Failed to send feedback notification. Please try again later.")

