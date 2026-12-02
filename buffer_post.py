"""Programa el reto del día en los dos canales autorizados de Buffer."""

import argparse
import json
import os
import time
from datetime import date, datetime, time as clock_time, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

API = "https://api.buffer.com"
MADRID = ZoneInfo("Europe/Madrid")
POSTING_HOURS = {
    # De lunes a domingo. Hora peninsular española.
    "instagram": (19, 19, 18, 20, 22, 21, 21),
    "tiktok": (13, 20, 21, 13, 18, 17, 9),
}
DESCRIPTIONS = {
    "odd": (
        "Solo una casilla tiene el número exacto. ¿En qué segundo lo viste?",
        "Se parecen tanto que es fácil pasar por encima. ¿Lo encuentras en una sola pasada?",
        "Fíjate en cada cifra. ¿Cuánto tardaste en dar con la casilla correcta?",
        "Los números se repiten y uno aparece una sola vez. ¿Lo pillaste antes de la pista?",
    ),
    "sequence": (
        "Hay un truco escondido entre los números. Elige A, B, C o D antes de la pista.",
        "¿Tu primera respuesta sigue siendo la misma al final? Elige A, B, C o D.",
        "Siete números y un hueco. ¿Te basta con mirarlos una vez?",
        "La serie parece saltarse su propia regla. ¿Qué número pondrías en el hueco?",
    ),
    "memory": (
        "Tienes unos segundos para memorizar las figuras. Después cambia una sola casilla. ¿Cuál?",
        "Memoriza el tablero y elige una casilla cuando vuelva. ¿La acertaste a la primera?",
        "Mira el tablero antes de que desaparezca. Al volver, una figura ya no es la misma.",
        "Pon a prueba a quien siempre gana los juegos de memoria. Solo cambia una figura.",
    ),
}
HASHTAGS = {
    "odd": "#PillaloEn30 #RetoVisual #EncuentraElDiferente",
    "sequence": "#PillaloEn30 #Acertijo #RetoDeLogica",
    "memory": "#PillaloEn30 #RetoVisual #RetoDeMemoria",
}
INVITATIONS = (
    "Mañana hay otro reto de 30 segundos. Síguenos para jugarlo.",
    "Pásaselo a quien siempre encuentra el truco.",
    "Si te ha picado la curiosidad, mañana hay otro reto.",
    "Reta a alguien y comparad cuánto tardasteis.",
)


def api(query):
    request = Request(
        API, data=json.dumps({"query": query}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['BUFFER_API_KEY']}"},
    )
    try:
        with urlopen(request, timeout=35) as response:
            data = json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"Buffer respondió con HTTP {error.code}.") from None
    except URLError:
        raise RuntimeError("No se pudo conectar a Buffer.") from None
    if data.get("errors"):
        messages = "; ".join(error["message"] for error in data["errors"])
        raise RuntimeError(messages)
    return data["data"]


def channels(organization):
    return api("""query {
      channels(input: {organizationId: %s}) { id name displayName service }
    }""" % json.dumps(organization))["channels"]


def organizations():
    return api("query { account { organizations { id name } } }")["account"]["organizations"]


def destinations(organization):
    org_ids = [organization] if organization else [item["id"] for item in organizations()]
    channel_ids = {platform: os.getenv(f"BUFFER_{platform.upper()}_CHANNEL") for platform in POSTING_HOURS}
    candidates = []
    for org_id in org_ids:
        selected = {}
        for channel in channels(org_id):
            platform = channel["service"].lower()
            if platform not in channel_ids:
                continue
            expected_id = channel_ids[platform]
            handles = {str(channel.get(field) or "").lstrip("@").casefold() for field in ("name", "displayName")}
            matches = channel["id"] == expected_id if expected_id else "pillaloen30" in handles
            if matches:
                selected.setdefault(platform, []).append(channel)
        if all(len(selected.get(platform, [])) == 1 for platform in channel_ids):
            candidates.append((org_id, [selected[platform][0] for platform in channel_ids]))
    if len(candidates) != 1:
        raise SystemExit("Buffer debe identificar una sola pareja de canales de Píllalo en 30. Revisa las conexiones y las variables BUFFER_*.")
    return candidates[0]


def check_video(url):
    for attempt in range(7):
        try:
            with urlopen(Request(url, method="HEAD"), timeout=15) as response:
                if response.headers.get_content_type() == "video/mp4":
                    return
        except (URLError, TimeoutError):
            pass
        if attempt < 6:
            time.sleep(10)
    raise RuntimeError("El MP4 aún no es accesible públicamente en GitHub Pages.")


def already_queued(organization, channel, prefix):
    recent = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(timespec="seconds")
    cursor = None
    while True:
        after = f", after: {json.dumps(cursor)}" if cursor else ""
        posts = api("""query {
          posts(first: 50%s, input: {
            organizationId: %s
            sort: [{field: createdAt, direction: desc}]
            filter: {channelIds: [%s], status: [scheduled, sent, error], createdAt: {start: %s}}
          }) {
            edges { node { text status } }
            pageInfo { hasNextPage endCursor }
          }
        }""" % (after, json.dumps(organization), json.dumps(channel), json.dumps(recent)))["posts"]
        for edge in posts["edges"]:
            node = edge["node"]
            if (node["text"] or "").startswith(prefix):
                if node["status"] == "error":
                    raise RuntimeError("El reto ya se envió y falló en Buffer. Revísalo en su panel.")
                return True
        info = posts["pageInfo"]
        if not info["hasNextPage"]:
            return False
        cursor = info["endCursor"]


def queue(organization, channel, item, url, publish_at):
    prefix = f"Reto {item['number']:03d} | "
    if already_queued(organization, channel["id"], prefix):
        print(f"{channel['service']}: el reto ya está registrado.")
        return
    mode = item["type"]
    descriptions = DESCRIPTIONS[mode]
    opening = descriptions[(item["number"] // 3) % len(descriptions)]
    if item["number"] == 1:
        opening = "Una figura está girada. ¿Cuántos segundos tardas en verla?"
    invitation = INVITATIONS[(item["number"] - 1) % len(INVITATIONS)]
    if not item.get("show_solution", True):
        invitation = "Deja tu respuesta en los comentarios."
    caption = "\n\n".join((prefix + opening, invitation, HASHTAGS[mode]))
    platform = channel["service"].lower()
    disclosure = "true" if item.get("narrated") else "false"
    metadata = {
        "instagram": f"instagram: {{type: reel, shouldShareToFeed: true, isAiGenerated: {disclosure}}}",
        "tiktok": f"tiktok: {{isAiGenerated: {disclosure}}}",
    }[platform]
    payload = {
        "text": caption, "channelId": channel["id"], "dueAt": publish_at,
        "video": url,
    }
    post = api("""mutation {
      createPost(input: {
        text: %(text)s
        channelId: %(channelId)s
        schedulingType: automatic
        mode: customScheduled
        dueAt: %(dueAt)s
        metadata: {%(metadata)s}
        assets: [{video: {url: %(video)s, metadata: {thumbnailOffset: 1000}}}]
      }) {
        ... on PostActionSuccess { post { id dueAt } }
        ... on MutationError { message }
      }
    }""" % ({key: json.dumps(value) for key, value in payload.items()} | {"metadata": metadata}))["createPost"]
    if not post.get("post"):
        raise RuntimeError(post.get("message", "Buffer no confirmó la publicación."))
    print(f"{channel['service']}: reto programado para {post['post']['dueAt']}.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--list-channels", action="store_true")
    parser.add_argument("--site")
    parser.add_argument("--date", type=date.fromisoformat)
    args = parser.parse_args()
    organization = os.getenv("BUFFER_ORGANIZATION")
    if not os.getenv("BUFFER_API_KEY"):
        raise SystemExit("Falta configurar el secreto BUFFER_API_KEY.")
    if args.list_channels:
        for item in organizations():
            print(f"Organización {item['name']}: {item['id']}")
            for channel in channels(item["id"]):
                print(f"  {channel['service']} {channel['displayName'] or channel['name']}: {channel['id']}")
        return
    if not args.date or not args.site:
        parser.error("Indica --date y --site.")
    item = json.loads(Path("dist/reto.json").read_text(encoding="utf-8"))
    if item["date"] != args.date.isoformat():
        raise SystemExit("La fecha solicitada no coincide con el reto generado.")

    organization, targets = destinations(organization)

    today = datetime.now(MADRID).date()
    if args.date not in (today, today + timedelta(days=1)):
        raise SystemExit("Solo se programa automáticamente el reto de hoy o de mañana (hora de Madrid).")

    url = urljoin(args.site.rstrip("/") + "/", item["video"])
    check_video(url)
    failures = []
    for target in targets:
        platform = target["service"].lower()
        hour = POSTING_HOURS[platform][args.date.weekday()]
        planned = datetime.combine(args.date, clock_time(hour), MADRID)
        if planned <= datetime.now(MADRID) + timedelta(minutes=5):
            print(f"{platform}: se omite la franja de las {planned:%H:%M} porque ya pasó o faltan menos de cinco minutos.")
            continue
        when = planned.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        try:
            queue(organization, target, item, url, when)
        except RuntimeError as error:
            failures.append(f"{platform}: {error}")

    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
