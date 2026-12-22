import asyncio
import json
from backend.tech_analyzer import analyze_email

# Sample phishing email content
sample_email = """
From: support@paypal.com
Reply-To: customer-service@paypa1-onboarding.xyz
Subject: Urgent: Account Verification Required

Dear Customer,

Your account requires immediate verification. Please click the link below to complete the process:

https://bit.ly/demo-offer

Failure to verify within 24 hours will result in account suspension.

Best regards,
PayPal Security Team
"""

async def test_tech_analyzer():
    print("Testing tech_analyzer with sample email...")
    print("Sample email content:")
    print(sample_email)
    print("\n")
    
    # Load brands data directly from json file
    with open('backend/data/brands.json', 'r') as f:
        brands_data = json.load(f)
    
    print(f"Brands data sample: {brands_data[:5]}")  # Show first 5 brands
    
    # Analyze the email
    result = await analyze_email(sample_email, brands_data, use_demo_cache=True)
    
    print("\nHeader Analysis:")
    print(json.dumps(result['headers'], indent=2))
    
    print("\nURL Analysis:")
    for analysis in result['url_analyses']:
        print(json.dumps(analysis, indent=2))
    
    print("\nTest completed successfully!")

if __name__ == "__main__":
    asyncio.run(test_tech_analyzer())