import requests
import json
import time

OPSPILOT_URL = "http://localhost:5000/api/jira/webhook"

def simulate_jira_webhook():
    print("=" * 60)
    print("🚀 MOCK JIRA SERVER - SIMULATING TICKET CTM-40422")
    print("=" * 60)
    
    payload = {
        "event": "jira:issue_created",
        "issue": {
            "key": "CTM-40422",
            "fields": {
                "summary": "[IaaS] Hỗ trợ thông kết nối từ đến hệ thống Lakehouse",
                "description": "Region VHHL1: 172.22.6.10-12 Gateway 172.22.6.1 Dest 10.102.62.93 NAT 172.22.126.4\nRegion HCM02: 172.18.5.96-98 Gateway 172.18.5.1 Dest 172.22.234.87 NAT 172.19.58.227",
                "priority": {"name": "High"},
                "issuetype": {"name": "Support"}
            }
        }
    }
    
    print(f"📡 Sending Webhook to FCI OpsPilot Engine ({OPSPILOT_URL})...")
    try:
        response = requests.post(OPSPILOT_URL, json=payload, timeout=5)
        print(f"✅ Response from OpsPilot Engine: {response.status_code}")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"❌ Could not connect to OpsPilot Engine: {e}")
        print("Please make sure 'python app.py' is running in another terminal.")

if __name__ == "__main__":
    simulate_jira_webhook()
