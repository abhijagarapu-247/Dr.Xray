import sys
import os

# Add the working directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath('.')))

# Import the actual function
from email import message_from_string, utils

def parse_email_headers_test(raw_email: str) -> dict:
    """Test version of parse_email_headers"""
    try:
        email_message = message_from_string(raw_email)
        
        # Extract headers
        headers = {
            'from': email_message.get('From', ''),
            'reply_to': email_message.get('Reply-To', ''),
            'return_path': email_message.get('Return-Path', ''),
            'authentication_results': email_message.get('Authentication--results', '')
        }
        
        print(f"Headers from parsing: from='{headers['from']}', reply_to='{headers['reply_to']}'")
        
        # Extract domains from headers using parseaddr
        from_addr = utils.parseaddr(headers['from'])[1] if headers['from'] else ''
        reply_to_addr = utils.parseaddr(headers['reply_to'])[1] if headers['reply_to'] else ''
        
        print(f"Parsed addresses: from_addr='{from_addr}', reply_to_addr='{reply_to_addr}'")
        
        # Extract domain part from email address
        from_domain = from_addr.split('@')[1] if '@' in from_addr else ''
        reply_to_domain = reply_to_addr.split('@')[1] if '@' in reply_to_addr else ''
        
        print(f"Extracted domains: from_domain='{from_domain}', reply_to_domain='{reply_to_domain}'")
        
        # Check for mismatches
        sender_reply_mismatch = from_domain and reply_to_domain and from_domain != reply_to_domain
        
        # Check for SPF/DMARC failures (simplified check)
        spf_dmarc_fail = not headers['authentication_results'] or 'fail' in headers['authentication_results'].lower()
        
        return {
            "sender_reply_mismatch": sender_reply_mismatch,
            "spf_dmarc_fail": spf_dmarc_fail,
            "from_domain": from_domain,
            "reply_to_domain": reply_to_domain
        }
    except Exception as e:
        print(f"Exception occurred: {e}")
        return {
            "sender_reply_mismatch": False,
            "spf_dmarc_fail": False,
            "from_domain": '',
            "reply_to_domain": ''
        }

# Test with sample email
sample_email = """From: support@paypal.com
Reply-To: customer-service@paypa1-onboarding.xyz
Subject: Urgent: Account Verification Required

Dear Customer,

Your account requires immediate verification. Please click the link below to complete the process:

https://bit.ly/demo-offer

Failure to verify within 24 hours will result in account suspension.

Best regards,
PayPal Security Team
"""

print("Testing email parsing:")
result = parse_email_headers_test(sample_email)
print("Final result:", result)