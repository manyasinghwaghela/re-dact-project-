import requests
import json

url = "http://localhost:8000/redact-pdf"
files = {'file': ('input.pdf', open('input.pdf', 'rb'), 'application/pdf')}

try:
    print("Uploading input.pdf to the backend for redaction...")
    response = requests.post(url, files=files)
    
    if response.status_code == 200:
        print("Redaction successful!")
        print(f"Redaction Names: {response.headers.get('X-Redaction-Names')}")
        print(f"Redaction Financials: {response.headers.get('X-Redaction-Financials')}")
        print(f"Redaction Locations: {response.headers.get('X-Redaction-Locations')}")
        print(f"Redaction Total: {response.headers.get('X-Redaction-Total')}")
        
        with open('test_output.pdf', 'wb') as f:
            f.write(response.content)
        print("Saved redacted PDF to test_output.pdf")
    else:
        print(f"Failed with status code {response.status_code}: {response.text}")
except Exception as e:
    print(f"Error: {e}")
