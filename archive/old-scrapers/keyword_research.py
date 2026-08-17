import requests
import json
import base64

# DataForSEO credentials
login = "info@redflamegas.co.za"
password = "5c29a335fd1bfd18"
auth = base64.b64encode(f"{login}:{password}".encode()).decode()

# Keywords to research - SA remote jobs niche
keywords = [
    "remote jobs south africa",
    "online jobs south africa",
    "work from home jobs south africa",
    "remote work south africa",
    "job board south africa",
    "vacancies south africa",
    "remote jobs cape town",
    "remote jobs johannesburg",
    "online work south africa",
    "sa remote jobs",
    "work from home jobs sa",
    "remote job board",
    "find remote jobs",
    "online vacancies south africa",
    "home based jobs south africa",
]

# Build request payload
tasks = []
for kw in keywords:
    tasks.append({
        "language_code": "en",
        "location_code": 2710,  # South Africa
        "keyword": kw,
        "search_partners": False,
    })

payload = [{
    "keywords": keywords,
    "language_code": "en",
    "location_code": 2710,
    "search_partners": False,
}]

# Try bulk approach - one request for all keywords
print("Sending keyword research request to DataForSEO...")
resp = requests.post(
    "https://api.dataforseo.com/v3/keywords_data/google/search_volume/live",
    auth=(login, password),
    json=payload,
    timeout=30,
)

print(f"Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(json.dumps(data, indent=2)[:5000])
    # Save full response
    with open(r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board\keyword_research_raw.json", "w") as f:
        json.dump(data, f, indent=2)
    print("\nFull response saved to keyword_research_raw.json")
else:
    print(f"Error: {resp.text[:2000]}")
