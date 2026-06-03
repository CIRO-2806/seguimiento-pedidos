import json
import os
import csv
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, date, timedelta

from model.constants import CSV_FILE, CONFIG_FILE, HISTORIAL_FILE


def _parse_datetime(s):
    if not s:
        return None
    s = s.strip().replace("Z", "+00:00")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S%z",
                "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(s, fmt)
        except:
            pass
    try:
        return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
    except:
        pass
    return None


def cargar_turnos_csv():
    turnos = []
    if not os.path.exists(CSV_FILE):
        return turnos
    try:
        with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("Canceled", "").lower() == "true":
                    continue

                pedido = ""
                for i in range(1, 7):
                    q = (row.get(f"Question {i}", "") or "").lower()
                    r = (row.get(f"Response {i}", "") or "").strip().replace("\n", " + ")
                    if not r:
                        continue
                    if "pedido" in q or "ot" in q:
                        pedido = r
                    elif "tel" in q:
                        pedido = pedido or r

                start = row.get("Start Date & Time", "")
                dt = _parse_datetime(start)
                end = row.get("End Date & Time", "")

                turnos.append({
                    "nombre": (row.get("Invitee Name", "") or "").strip() or (row.get("Invitee First Name", "") or "").strip(),
                    "fecha": dt.strftime("%d/%m/%Y") if dt else (start[:10] if start else ""),
                    "hora": dt.strftime("%H:%M") if dt else (start[11:16] if len(start) >= 16 else ""),
                    "hora_fin": end[11:16] if end and len(end) >= 16 else "",
                    "datetime": dt,
                    "tipo": (row.get("Event Type Name", "") or "").strip(),
                    "pedido": pedido,
                    "patente": "",
                    "telefono": "",
                    "asesor": "",
                    "observaciones": "",
                    "email": (row.get("Invitee Email", "") or "").strip(),
                })
    except:
        return []

    turnos.sort(key=lambda t: (t["datetime"] is None, t["datetime"] or datetime.min))
    return turnos


def cargar_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}


def guardar_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def descubrir_organizacion(token):
    if not token:
        return None
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    try:
        req = urllib.request.Request("https://api.calendly.com/users/me", headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode()
            data = json.loads(raw)
        uri = data.get("resource", {}).get("current_organization", "")
        return uri if uri else None
    except urllib.error.HTTPError as e:
        detalle = f"HTTP {e.code}: {e.reason}"
        try:
            body = e.read().decode()
            detalle += f" - {body[:200]}"
        except:
            pass
        return detalle
    except Exception as e:
        return f"{type(e).__name__}: {e}"


def _diagnostico_api():
    resultado = {"ok": False, "mensaje": ""}
    try:
        config = cargar_config()
        token = config.get("calendly_token", "")
        org_uri = config.get("calendly_org_uri", "")

        if not token or not org_uri:
            resultado["mensaje"] = "API no configurada - falta token u organization URI"
            return resultado

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        url = f"https://api.calendly.com/scheduled_events?organization={urllib.parse.quote(org_uri)}&count=5"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())

        eventos = data.get("collection", [])
        resultado["eventos_api"] = len(eventos)

        if eventos:
            primero = eventos[0]
            resultado["ok"] = True
            resultado["mensaje"] = (
                f"API OK - {len(eventos)} eventos encontrados\n\n"
                f"Primer evento:\n"
                f"  Nombre: {primero.get('name', 'N/A')}\n"
                f"  Inicio: {primero.get('start_time', 'N/A')}\n"
                f"  Status: {primero.get('status', 'N/A')}\n"
                f"  URI: {primero.get('uri', 'N/A')[:60]}..."
            )
        else:
            resultado["mensaje"] = (
                f"API conecta pero devuelve 0 eventos\n\n"
                f"Posibles causas:\n"
                f"1. La Organization URI no es la correcta\n"
                f"2. No hay eventos programados en esta org\n"
                f"3. El token no tiene acceso a estos eventos"
            )
    except urllib.error.HTTPError as e:
        resultado["mensaje"] = f"Error HTTP {e.code}: {e.reason}"
    except Exception as e:
        resultado["mensaje"] = f"Error: {type(e).__name__}: {e}"
    return resultado


def cargar_turnos_api():
    config = cargar_config()
    token = config.get("calendly_token", "")
    org_uri = config.get("calendly_org_uri", "")
    if not token or not org_uri:
        return None

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    turnos = []
    page_token = None

    try:
        while True:
            url = f"https://api.calendly.com/scheduled_events?organization={urllib.parse.quote(org_uri)}&count=50"
            if page_token:
                url += f"&page_token={urllib.parse.quote(page_token)}"

            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode())

            for event in data.get("collection", []):
                if event.get("status") == "canceled":
                    continue

                start_str = event.get("start_time", "")
                dt = _parse_datetime(start_str)
                end_str = event.get("end_time", "")

                nombre = ""
                pedido = ""
                email = ""
                telefono = ""

                event_uuid = event["uri"].rstrip("/").split("/")[-1]
                try:
                    inv_url = f"https://api.calendly.com/scheduled_events/{event_uuid}/invitees"
                    inv_req = urllib.request.Request(inv_url, headers=headers)
                    with urllib.request.urlopen(inv_req, timeout=15) as inv_resp:
                        inv_data = json.loads(inv_resp.read().decode())
                    for invitee in inv_data.get("collection", []):
                        nombre = invitee.get("name", "") or nombre
                        email = invitee.get("email", "") or email
                        for qa in invitee.get("questions_and_answers", []):
                            ql = (qa.get("question", "") or "").lower()
                            a = (qa.get("answer", "") or "").strip()
                            if "pedido" in ql or "ot" in ql:
                                pedido = a
                            elif "tel" in ql:
                                telefono = a
                except:
                    pass

                turnos.append({
                    "nombre": nombre or event.get("name", ""),
                    "fecha": dt.strftime("%d/%m/%Y") if dt else (start_str[:10] if start_str else ""),
                    "hora": dt.strftime("%H:%M") if dt else (start_str[11:16] if start_str and len(start_str) >= 16 else ""),
                    "hora_fin": end_str[11:16] if end_str and len(end_str) >= 16 else "",
                    "datetime": dt,
                    "tipo": event.get("name", ""),
                    "pedido": pedido,
                    "patente": "",
                    "telefono": telefono,
                    "asesor": "",
                    "observaciones": "",
                    "email": email,
                })

            page_token = data.get("pagination", {}).get("next_page_token")
            if not page_token:
                break

        turnos.sort(key=lambda t: (t["datetime"] is None, t["datetime"] or datetime.min))
        return turnos

    except urllib.error.HTTPError:
        return None
    except Exception:
        return []


def formatear_fecha_relativa(d):
    hoy = date.today()
    if d == hoy:
        return "Hoy"
    if d == hoy + timedelta(days=1):
        return "Mañana"
    if d == hoy - timedelta(days=1):
        return "Ayer"
    delta = (d - hoy).days
    if 0 < delta <= 7:
        return f"En {delta} días"
    if 0 < delta <= 14:
        return f"En {delta} días"
    return d.strftime("%d/%m/%Y")


def cargar_lista_espera():
    from model.constants import DATA_FILE
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []


def guardar_lista_espera(clientes):
    from model.constants import DATA_FILE
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(clientes, f, ensure_ascii=False, indent=2)


def cargar_historial():
    if os.path.exists(HISTORIAL_FILE):
        try:
            with open(HISTORIAL_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []


def guardar_historial(registro):
    historial = cargar_historial()
    historial.append(registro)
    with open(HISTORIAL_FILE, "w", encoding="utf-8") as f:
        json.dump(historial, f, ensure_ascii=False, indent=2)
