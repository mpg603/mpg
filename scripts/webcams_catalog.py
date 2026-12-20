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
AQ = dict(country="Antarctica", country_es="Antártida", countryCode="AQ", timezone="Antarctica/Casey", provider="aad", category="research station",
          source="Australian Antarctic Division", sourceUrl="https://www.antarctica.gov.au/antarctic-operations/webcams/", refresh=600,
          url="https://images.antarctica.gov.au/webcams/{id}/latest.jpg")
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
 (AQ, "casey", "Casey Station", "Wilkes Land", "Tierra de Wilkes", "Research station", "Estación de investigación", -66.2824, 110.5276, "Antarctica/Casey"),
 (AQ, "davis", "Davis Station", "Vestfold Hills", "Colinas Vestfold", "Research station", "Estación de investigación", -68.5767, 77.9673, "Antarctica/Davis"),
 (AQ, "mawson", "Mawson Station", "Mac. Robertson Land", "Tierra de Mac. Robertson", "Research station", "Estación de investigación", -67.6030, 62.8737, "Antarctica/Mawson"),
]
# YouTube live streams: each one was opened and showed "N watching now" on its watch page, and its embed answered YouTube's oEmbed check.
# (country, country_es, code, timezone, video id, locality, region, region_es, view, view_es, lat, lon, channel name, channel url)
YT = [
 ("Belgium", "Bélgica", "BE", "Europe/Brussels", "TTrzSdVej30", "Oudenaarde", "East Flanders", "Flandes Oriental", "View from the Leeshuis library", "Vista desde la biblioteca Leeshuis", 50.8427, 3.6020, "Stad Oudenaarde", "https://www.youtube.com/@oudenaardestad"),
 ("Norway", "Noruega", "NO", "Europe/Oslo", "_h_ICRmlXgg", "Måløy", "Vestland", "Vestland", "Town view", "Vista del pueblo", 61.9303, 5.1108, "Live Norway", "https://www.youtube.com/@LiveNorway"),
 ("Canada", "Canadá", "CA", "America/Moncton", "ykmhNHI6EiM", "Saint John", "New Brunswick", "Nuevo Brunswick", "Peninsula Princess ferry", "Ferri Peninsula Princess", 45.3215, -66.0926, "Tom Fournier", "https://www.youtube.com/@Tomfoolery1972"),
 ("Czech Republic", "República Checa", "CZ", "Europe/Prague", "mpwfjhmyEzw", "Lanškroun", "Pardubice Region", "Región de Pardubice", "Town square", "Plaza del pueblo", 49.9117, 16.6091, "Nordic Telecom Lanškroun", "https://www.youtube.com/@OMEGAtechsro"),
 ("Sweden", "Suecia", "SE", "Europe/Stockholm", "v7wWIO7brSM", "Kristianstad", "Skåne County", "Condado de Escania", "Stora Torg square", "Plaza Stora Torg", 56.0314, 14.1534, "Bredband i Kristianstad AB", "https://www.youtube.com/@bredbandikristianstad"),
 ("Latvia", "Letonia", "LV", "Europe/Riga", "C_rHCiW3XtU", "Ogre", "Ogre Municipality", "Municipio de Ogre", "Town square", "Plaza del pueblo", 56.816, 24.6045, "Ogres novads", "https://www.youtube.com/@ogresnovads4843"),
 ("Ireland", "Irlanda", "IE", "Europe/Dublin", "oxx7MqjhOpw", "Dublin", "Leinster", "Leinster", "Ships entering Dublin Port", "Barcos entrando en el puerto de Dublín", 53.3465, -6.215, "Dublin Port", "https://www.youtube.com/@dublinportco"),
 ("Portugal", "Portugal", "PT", "Europe/Lisbon", "w7rzgn6WXs8", "Portimão", "Algarve", "Algarve", "Marina", "Puerto deportivo", 37.1225, -8.5295, "Playocean", "https://www.youtube.com/@PlayoceanLive"),
 ("Switzerland", "Suiza", "CH", "Europe/Zurich", "QIt1FaDMnQc", "Lucerne", "Lucerne", "Lucerna", "City view from the Hauptpost tower", "Vista de la ciudad desde la torre de Correos", 47.0506, 8.3105, "Tele1", "https://www.youtube.com/@Tele1AG"),
 ("Iceland", "Islandia", "IS", "Atlantic/Reykjavik", "exshoGpNXZk", "Reykjavík", "Capital Region", "Región Capital", "Sky over Reykjavík", "Cielo sobre Reikiavik", 64.1523, -21.9495, "Aurora Reykjavík", "https://www.youtube.com/@aurorareykjavik"),
 ("Mexico", "México", "MX", "America/Cancun", "NeHO46kDJ20", "Cancún", "Quintana Roo", "Quintana Roo", "Punta Cancún", "Punta Cancún", 21.1357, -86.7457, "Webcams de México TV", "https://www.youtube.com/@WebcamsMXCanal4"),
 ("Brazil", "Brasil", "BR", "America/Sao_Paulo", "A9Ztonz1Lgs", "Rio de Janeiro", "Rio de Janeiro", "Río de Janeiro", "Copacabana, Posto 6", "Copacabana, Posto 6", -22.9855, -43.19, "Homes in Rio", "https://www.youtube.com/@homesinrio3840"),
 ("Malta", "Malta", "MT", "Europe/Malta", "JwSmIrCADJQ", "Valletta", "Malta", "Malta", "Grand Harbour", "Gran Puerto", 35.896, 14.519, "Grand Harbour Live", "https://www.youtube.com/@GrandHarbourLive"),
 ("Australia", "Australia", "AU", "Australia/Sydney", "5uZa3-RMFos", "Sydney", "New South Wales", "Nueva Gales del Sur", "Sydney Harbour", "Bahía de Sídney", -33.8587, 151.214, "WebcamSydney", "https://www.youtube.com/@webcamsydney"),
 ("United States", "Estados Unidos", "US", "America/New_York", "cmkAbDUEoyA", "Hollywood", "Florida", "Florida", "Beach Broadwalk", "Paseo marítimo de la playa", 26.0125, -80.1167, "City of Hollywood", "https://www.youtube.com/@HollywoodFLCH78"),
 ("France", "Francia", "FR", "Europe/Paris", "asO_10T0k2k", "Cannes", "Provence-Alpes-Côte d'Azur", "Provenza-Alpes-Costa Azul", "Quai Laubeuf", "Quai Laubeuf", 43.5495, 7.0158, "Cannes webcams", "https://www.youtube.com/@canneswebcamquailaubeuf6467"),
 ("Germany", "Alemania", "DE", "Europe/Berlin", "VAS9A0LRGHA", "Munich", "Bavaria", "Baviera", "Marienplatz", "Marienplatz", 48.1374, 11.5755, "Ludwig Beck", "https://www.youtube.com/@LUDWIGBECKM%C3%9CNCHEN"),
 ("Italy", "Italia", "IT", "Europe/Rome", "r8N6IsoIkTk", "Venice", "Veneto", "Véneto", "Grand Canal", "Gran Canal", 45.4418, 12.3213, "I Love You Venice", "https://www.youtube.com/@iloveyouvenice"),
 ("Spain", "España", "ES", "Europe/Madrid", "sxgx5ZqAAxo", "Málaga", "Andalusia", "Andalucía", "Port and cruise pier", "Puerto y muelle de cruceros", 36.714, -4.412, "meteo365es", "https://www.youtube.com/@meteo365es"),
 ("United Kingdom", "Reino Unido", "GB", "Europe/London", "c1-8Qg8bQec", "Dartmouth", "Devon, England", "Devon, Inglaterra", "River Dart and waterfront", "Río Dart y paseo marítimo", 50.3507, -3.5792, "Coast Cams", "https://www.youtube.com/@CoastCams247"),
 ("Argentina", "Argentina", "AR", "America/Argentina/Buenos_Aires", "FqgTC1hW2TE", "Necochea", "Buenos Aires Province", "Provincia de Buenos Aires", "Beach", "Playa", -38.593, -58.738, "Nahuel Valentini", "https://www.youtube.com/@NahuValentini"),
 ("Namibia", "Namibia", "NA", "Africa/Windhoek", "ydYDqZQpim8", "Namib Desert", "Hardap Region", "Región de Hardap", "Waterhole wildlife", "Fauna en el abrevadero", -24.83, 15.82, "NamibiaCam (Gondwana Collection)", "https://www.youtube.com/@NamibiaCam"),
 ("Singapore", "Singapur", "SG", "Asia/Singapore", "jGK19cpq4M0", "Singapore", "Central Region", "Región Central", "View over the city centre", "Vista del centro de la ciudad", 1.284, 103.851, "Christoph Burgdorfer", "https://www.youtube.com/@cburgdorfer"),
 ("Sint Maarten", "Sint Maarten", "SX", "America/Lower_Princes", "2IQmpCXbOmM", "Maho Beach", "Sint Maarten", "Sint Maarten", "Planes landing over the beach", "Aviones aterrizando sobre la playa", 18.0414, -63.122, "Flightradar24", "https://www.youtube.com/@Flightradar24DotCom"),
 ("Barbados", "Barbados", "BB", "America/Barbados", "XLDtjtfqIYw", "Christ Church", "Christ Church", "Christ Church", "Airport arrivals", "Llegadas del aeropuerto", 13.0746, -59.4925, "Belle Imagery", "https://www.youtube.com/@belleimagery"),
 ("Anguilla", "Anguila", "AI", "America/Anguilla", "SPj4hMttgJM", "Sandy Ground", "Anguilla", "Anguila", "Elvis' Beach Bar", "Elvis' Beach Bar", 18.2022, -63.077, "Caribbean Webcams", "https://www.youtube.com/@caribbeanwebcams212"),
 ("Aruba", "Aruba", "AW", "America/Aruba", "_ZXMjk5K0_s", "Eagle Beach", "Aruba", "Aruba", "Costa Linda Beach Resort", "Costa Linda Beach Resort", 12.5493, -70.0546, "SHOWME Caribbean", "https://www.youtube.com/@SHOWMECaribbean"),
 ("Curaçao", "Curazao", "CW", "America/Curacao", "loHbMM9JfCs", "Willemstad", "Curaçao", "Curazao", "Mambo Beach", "Mambo Beach", 12.0833, -68.8869, "SHOWME Caribbean", "https://www.youtube.com/@SHOWMECaribbean"),
 ("British Virgin Islands", "Islas Vírgenes Británicas", "VG", "America/Tortola", "V_I168MM-ik", "Jost Van Dyke", "British Virgin Islands", "Islas Vírgenes Británicas", "White Bay, Soggy Dollar Bar", "Bahía White, Soggy Dollar Bar", 18.4425, -64.7575, "Soggy Dollar", "https://www.youtube.com/@SoggyDollar"),
 ("U.S. Virgin Islands", "Islas Vírgenes de EE. UU.", "VI", "America/St_Thomas", "2wqpy036z24", "Cruz Bay, St. John", "St. John", "St. John", "Beach bar on Cruz Bay", "Bar de playa en Cruz Bay", 18.331, -64.7935, "St. John USVI", "https://www.youtube.com/@GR8XVilla"),
 ("Ecuador", "Ecuador", "EC", "America/Guayaquil", "c3KfiiBTIvA", "Mindo", "Pichincha", "Pichincha", "Hummingbird feeders at Sachatamia Lodge", "Comederos de colibríes en Sachatamia Lodge", -0.05, -78.777, "Hummingbird Spot", "https://www.youtube.com/@HummingbirdSpot"),
 ("Panama", "Panamá", "PA", "America/Panama", "0xFARCdZ3vA", "Semaphore Hill", "Panamá Province", "Provincia de Panamá", "Hummingbird feeders at Canopy Tower", "Comederos de colibríes en Canopy Tower", 9.1608, -79.7469, "Cornell Lab Bird Cams", "https://www.allaboutbirds.org/cams/"),
 ("United States", "Estados Unidos", "US", "America/New_York", "x10vL6_47Dw", "Ithaca", "New York", "Nueva York", "Backyard bird feeder at Sapsucker Woods", "Comedero de aves en Sapsucker Woods", 42.4802, -76.451, "Cornell Lab Bird Cams", "https://www.allaboutbirds.org/cams/"),
 ("United States", "Estados Unidos", "US", "America/Denver", "NeKZVw6-EGg", "Dillon", "Colorado", "Colorado", "Town and reservoir view", "Vista del pueblo y el embalse", 39.63, -106.0434, "Dillon Colorado", "https://www.youtube.com/watch?v=NeKZVw6-EGg"),
 ("United States", "Estados Unidos", "US", "America/Chicago", "GSL6ltzi5vE", "Duluth", "Minnesota", "Minnesota", "View from the WDIO tower", "Vista desde la torre de WDIO", 46.7867, -92.1005, "WDIO TowerCam", "https://www.youtube.com/@WDIONews"),
 ("Thailand", "Tailandia", "TH", "Asia/Bangkok", "Fw9hgttWzIg", "Lamai, Koh Samui", "Surat Thani", "Surat Thani", "Beach at Crystal Bay Beach Resort", "Playa del Crystal Bay Beach Resort", 9.4686, 100.0514, "The Real Samui Webcam", "https://www.youtube.com/@TheRealSamuiWebcam"),
 ("Portugal", "Portugal", "PT", "Europe/Lisbon", "GeQVAs9N490", "Albufeira", "Algarve", "Algarve", "Beach from Hotel Sol e Mar", "Playa desde el Hotel Sol e Mar", 37.0878, -8.253, "WEBCAMS ONLINE", "https://www.youtube.com/@WebcamsOnline"),
 ("United States", "Estados Unidos", "US", "America/Denver", "M0B75QEesEU", "Breckenridge", "Colorado", "Colorado", "Main Street looking toward Peak 8", "Calle Main mirando hacia Peak 8", 39.4817, -106.0384, "Gilson TV", "https://www.youtube.com/@gilsongrouptv"),
 ("United States", "Estados Unidos", "US", "America/Chicago", "EbVlhVeD3jA", "Duluth", "Minnesota", "Minnesota", "Bayfront Park and the Aerial Lift Bridge", "Bayfront Park y el puente levadizo", 46.7794, -92.096, "Duluth Harbor Cam", "https://www.youtube.com/@DuluthHarborCam1"),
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
for row in ROWS:
    P, cid, loc, reg, reg_es, name, name_es, lat, lon = row[:9]
    tzo = row[9] if len(row) > 9 else P["timezone"]
    out.append({
        "id": f"{P['provider']}-{cid}".lower(), "name": name, "name_es": name_es, "locality": loc, "region": reg, "region_es": reg_es,
        "country": P["country"], "country_es": P["country_es"], "countryCode": P["countryCode"],
        "latitude": lat, "longitude": lon, "locationKind": "exact", "timezone": tzo, "cellId": cell_of(lat, lon),
        "category": P.get("category", "road"), "night": False, "provider": P["provider"], "providerCameraId": cid, "mediaType": "still_image",
        "refreshSeconds": P["refresh"], "embedUrl": P["url"].format(id=cid), "cameraUrl": P["url"].format(id=cid), "sourceUrl": P["sourceUrl"], "attribution": P["source"],
        "embeddingPermitted": True, "status": "ok", "lastChecked": CHECKED, "lastSuccessfulCheck": CHECKED})
ids = [c["id"] for c in out]
assert len(ids) == len(set(ids))
path = os.path.join(os.path.dirname(__file__), "..", "webcams", "cameras.json")
os.makedirs(os.path.dirname(path), exist_ok=True)
json.dump({"version": 1, "updated": CHECKED, "cameras": out}, open(path, "w"), ensure_ascii=False, indent=1)
cells = {c["cellId"] for c in out}
print(len(out), "cameras,", len(cells), "cells,", len({c["countryCode"] for c in out}), "countries")
