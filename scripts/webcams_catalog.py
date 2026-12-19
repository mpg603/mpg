"""Builds webcams/cameras.json, the catalogue behind the "Somewhere, Right Now" card.
Every camera below was opened and seen working before it was added (see lastChecked). Add a camera by adding one row,
then run:  python3 scripts/webcams_catalog.py   (needs nothing but Python). Cells are the same HEALPix cells as the news grid."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from discover import cell_of

CHECKED = "2026-12-19"
FI = dict(country="Finland", country_es="Finlandia", countryCode="FI", timezone="Europe/Helsinki", provider="digitraffic",
          source="Fintraffic (digitraffic.fi)", sourceUrl="https://www.digitraffic.fi/en/road-traffic/", refresh=300,
          url="https://weathercam.digitraffic.fi/{id}.jpg")
NZ = dict(country="Aotearoa New Zealand", country_es="Aotearoa Nueva Zelanda", countryCode="NZ", timezone="Pacific/Auckland", provider="nzta",
          source="NZ Transport Agency Waka Kotahi", sourceUrl="https://www.journeys.nzta.govt.nz/traffic-cameras", refresh=120,
          url="https://www.trafficnz.info/camera/{id}.jpg")
# (provider defaults, camera id at the provider, nearest settlement, region, region in Spanish, view name, view in Spanish, lat, lon)
ROWS = [
 (FI, "C1456801", "Rovaniemi", "Lapland", "Laponia", "Highway 4, Arctic Circle", "Carretera 4, Círculo Polar Ártico", 66.538124, 25.785034),
 (FI, "C1456701", "Tornio", "Lapland", "Laponia", "Highway 29, Kyläjoki", "Carretera 29, Kyläjoki", 65.835643, 24.262482),
 (FI, "C1250901", "Kuusamo", "Northern Ostrobothnia", "Ostrobotnia del Norte", "Highway 5, Ruka", "Carretera 5, Ruka", 66.165673, 29.119130),
 (FI, "C1262001", "Oulu", "Northern Ostrobothnia", "Ostrobotnia del Norte", "Highway 4, Kello", "Carretera 4, Kello", 65.106688, 25.428522),
 (FI, "C1250801", "Pyhäntä", "Northern Ostrobothnia", "Ostrobotnia del Norte", "Highway 28", "Carretera 28", 64.097164, 26.338286),
 (FI, "C1251001", "Kuhmo", "Kainuu", "Kainuu", "Road 76, Tervasalmi", "Carretera 76, Tervasalmi", 64.085213, 29.098924),
 (FI, "C0150701", "Hanko", "Uusimaa", "Uusimaa", "Highway 25", "Carretera 25", 59.856454, 23.021452),
 (NZ, "657", "Picton", "Marlborough", "Marlborough", "State Highway 1, towards Picton", "Carretera estatal 1, hacia Picton", -41.301216, 173.996527),
 (NZ, "646", "Spring Creek", "Marlborough", "Marlborough", "State Highway 1", "Carretera estatal 1", -41.458547, 173.963118),
 (NZ, "650", "Blenheim", "Marlborough", "Marlborough", "State Highway 6, Springlands", "Carretera estatal 6, Springlands", -41.509186, 173.935201),
 (NZ, "739", "Taradale, Napier", "Hawke's Bay", "Bahía de Hawke", "State Highway 2, Taradale roundabout", "Carretera estatal 2, rotonda de Taradale", -39.511299, 176.876677),
 (NZ, "628", "Rakaia", "Canterbury", "Canterbury", "State Highway 1, Rakaia Bridge", "Carretera estatal 1, puente de Rakaia", -43.73792, 172.04519),
 (NZ, "714", "Tinwald, Ashburton", "Canterbury", "Canterbury", "State Highway 1", "Carretera estatal 1", -43.919632, 171.721055),
 (NZ, "654", "Auckland", "Auckland", "Auckland", "State Highway 16, Carrington Road", "Carretera estatal 16, Carrington Road", -36.87173, 174.71018),
 (NZ, "651", "Millwater, Silverdale", "Auckland", "Auckland", "State Highway 1", "Carretera estatal 1", -36.603273, 174.661741),
]
# YouTube live streams: each one was opened and showed "N watching now" on its watch page, and its embed answered YouTube's oEmbed check.
# (country, country_es, code, timezone, video id, locality, region, region_es, view, view_es, lat, lon, channel name, channel url)
YT = [
 ("Belgium", "Bélgica", "BE", "Europe/Brussels", "TTrzSdVej30", "Oudenaarde", "East Flanders", "Flandes Oriental", "View from the Leeshuis library", "Vista desde la biblioteca Leeshuis", 50.8427, 3.6020, "Stad Oudenaarde", "https://www.youtube.com/@oudenaardestad"),
 ("Norway", "Noruega", "NO", "Europe/Oslo", "_h_ICRmlXgg", "Måløy", "Vestland", "Vestland", "Town view", "Vista del pueblo", 61.9303, 5.1108, "Live Norway", "https://www.youtube.com/@LiveNorway"),
 ("Canada", "Canadá", "CA", "America/Moncton", "ykmhNHI6EiM", "Saint John", "New Brunswick", "Nuevo Brunswick", "Peninsula Princess ferry", "Ferri Peninsula Princess", 45.3215, -66.0926, "Tom Fournier", "https://www.youtube.com/@Tomfoolery1972"),
 ("Czech Republic", "República Checa", "CZ", "Europe/Prague", "mpwfjhmyEzw", "Lanškroun", "Pardubice Region", "Región de Pardubice", "Town square", "Plaza del pueblo", 49.9117, 16.6091, "Nordic Telecom Lanškroun", "https://www.youtube.com/@OMEGAtechsro"),
 ("Sweden", "Suecia", "SE", "Europe/Stockholm", "v7wWIO7brSM", "Kristianstad", "Skåne County", "Condado de Escania", "Stora Torg square", "Plaza Stora Torg", 56.0314, 14.1534, "Bredband i Kristianstad AB", "https://www.youtube.com/@bredbandikristianstad"),
]
out = []
for country, country_es, code, tz, vid, loc, reg, reg_es, name, name_es, lat, lon, chan, chan_url in YT:
    out.append({
        "id": f"youtube-{vid}".lower(), "name": name, "name_es": name_es, "locality": loc, "region": reg, "region_es": reg_es,
        "country": country, "country_es": country_es, "countryCode": code,
        "latitude": lat, "longitude": lon, "locationKind": "approximate", "timezone": tz, "cellId": cell_of(lat, lon),
        "category": "town", "night": True, "provider": "youtube", "providerCameraId": vid, "mediaType": "live_video",
        "refreshSeconds": 0, "embedUrl": f"https://www.youtube-nocookie.com/embed/{vid}", "cameraUrl": f"https://www.youtube.com/watch?v={vid}",
        "sourceUrl": chan_url, "attribution": f"{chan} (YouTube)",
        "embeddingPermitted": True, "status": "ok", "lastChecked": CHECKED, "lastSuccessfulCheck": CHECKED})
for P, cid, loc, reg, reg_es, name, name_es, lat, lon in ROWS:
    out.append({
        "id": f"{P['provider']}-{cid}".lower(), "name": name, "name_es": name_es, "locality": loc, "region": reg, "region_es": reg_es,
        "country": P["country"], "country_es": P["country_es"], "countryCode": P["countryCode"],
        "latitude": lat, "longitude": lon, "locationKind": "exact", "timezone": P["timezone"], "cellId": cell_of(lat, lon),
        "category": "road", "night": False, "provider": P["provider"], "providerCameraId": cid, "mediaType": "still_image",
        "refreshSeconds": P["refresh"], "embedUrl": P["url"].format(id=cid), "cameraUrl": P["url"].format(id=cid), "sourceUrl": P["sourceUrl"], "attribution": P["source"],
        "embeddingPermitted": True, "status": "ok", "lastChecked": CHECKED, "lastSuccessfulCheck": CHECKED})
ids = [c["id"] for c in out]
assert len(ids) == len(set(ids))
path = os.path.join(os.path.dirname(__file__), "..", "webcams", "cameras.json")
os.makedirs(os.path.dirname(path), exist_ok=True)
json.dump({"version": 1, "updated": CHECKED, "cameras": out}, open(path, "w"), ensure_ascii=False, indent=1)
cells = {c["cellId"] for c in out}
print(len(out), "cameras,", len(cells), "cells,", len({c["countryCode"] for c in out}), "countries")
