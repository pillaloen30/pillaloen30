"""Programa y verifica los retos en los canales autorizados de Buffer."""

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
PUBLISH_GRACE = timedelta(minutes=15)
RETRY_COOLDOWN = timedelta(minutes=30)
RECOVERY_WINDOW = timedelta(hours=24)
POST_STATE = "id status dueAt updatedAt externalLink schedulingType notificationStatus error { message }"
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
    except (URLError, TimeoutError):
        raise RuntimeError("No se pudo conectar a Buffer.") from None
    except ValueError:
        raise RuntimeError("Buffer no devolvió una respuesta válida.") from None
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
    selected = {platform: [] for platform in channel_ids}
    for org_id in org_ids:
        for channel in channels(org_id):
            platform = channel["service"].lower()
            if platform not in channel_ids:
                continue
            expected_id = channel_ids[platform]
            handles = {str(channel.get(field) or "").lstrip("@").casefold() for field in ("name", "displayName")}
            matches = channel["id"] == expected_id if expected_id else "pillaloen30" in handles
            if matches:
                selected[platform].append((org_id, channel))
    return selected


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


def matches_video_source(source, expected):
    return bool(source and expected and (
        source == expected or source.split("?voz=", 1)[0] == expected.split("?voz=", 1)[0]
    ))


def matching_posts(organization, channel, item, now, asset_url):
    prefix = f"Reto {item['number']:03d} | "
    expected = " ".join(caption_for(item).split())
    recent = iso(now - timedelta(days=4))
    matches = []
    ambiguous = False
    cursor = None
    while True:
        after = f", after: {json.dumps(cursor)}" if cursor else ""
        posts = api("""query {
          posts(first: 50%s, input: {
            organizationId: %s
            sort: [{field: createdAt, direction: desc}]
            filter: {
              channelIds: [%s], status: [scheduled, sending, sent, error, draft, needs_approval],
              createdAt: {start: %s}
            }
          }) {
            edges { node { text assets { type source } %s } }
            pageInfo { hasNextPage endCursor }
          }
        }""" % (after, json.dumps(organization), json.dumps(channel), json.dumps(recent), POST_STATE))["posts"]
        for edge in posts["edges"]:
            node = edge["node"]
            text = node["text"] or ""
            if text.startswith(prefix):
                matches.append(node)
                continue
            if " ".join(text.split()) != expected:
                continue
            assets = node.get("assets") or []
            if len(assets) == 1 and (assets[0].get("type") or "").lower() == "video" and matches_video_source(assets[0].get("source"), asset_url):
                matches.append(node)
            else:
                ambiguous = True
        info = posts["pageInfo"]
        if not info["hasNextPage"]:
            if ambiguous and not matches:
                raise RuntimeError("Coincide el texto, pero Buffer no confirma que sea el mismo vídeo. No se programará un duplicado.")
            return matches
        cursor = info["endCursor"]


def iso(moment):
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def buffer_time(value, default):
    return datetime.fromisoformat(value) if value else default


def is_published(post):
    return bool(post.get("externalLink")) or (
        post["status"] == "sent" and (
            post.get("schedulingType") == "automatic" or post.get("notificationStatus") == "markedAsPublished"
        )
    )


def check_publication(post, label):
    if is_published(post):
        link = post.get("externalLink")
        print(f"{label}: publicación confirmada por Buffer." + (f" {link}" if link else ""))
        return True
    return False


def publish_existing(post_id, label):
    result = api("""mutation {
      publishPostNow(input: {id: %s}) {
        ... on PostActionSuccess { post { %s } }
        ... on MutationError { message }
      }
    }""" % (json.dumps(post_id), POST_STATE))["publishPostNow"]
    # Una mutación aceptada por Buffer todavía puede estar en proceso.
    for attempt in range(3):
        post = (result.get("post") if attempt == 0 else None) or api(
            "query { post(input: {id: %s}) { %s } }" % (json.dumps(post_id), POST_STATE)
        )["post"]
        if check_publication(post, label):
            return
        if post["status"] != "sending" or attempt == 2:
            break
        time.sleep(8)
    if post["status"] == "sending" or (post["status"] == "scheduled" and result.get("post")):
        print(f"{label}: reintento en curso. Se comprobará en la siguiente revisión.")
        return
    raise RuntimeError((post.get("error") or {}).get("message") or result.get("message") or
                       f"Buffer no confirmó el reintento ({post['status']}).")


def caption_for(item):
    mode = item["type"]
    if mode == "story":
        # Mantener la identidad de las entradas antiguas ya programadas.
        if item.get("extreme"):
            from reto import COMMENT_PROMPT
            return "\n\n".join((item["opening"], COMMENT_PROMPT,
                                 "#PillaloEn30 #Acertijos #"+item["tag"]))
        invitations = ("¿Qué pista te dio la respuesta? Cuéntalo en los comentarios.",
                       "Deja tu respuesta y el razonamiento en los comentarios.",
                       "¿Te ha bastado con 30 segundos? Deja tu respuesta abajo.",
                       "¿Qué ha sido lo primero que has descartado? Te leo en comentarios.")
        return "\n\n".join((item["opening"], invitations[item["number"]%4],
                             "#PillaloEn30 #Acertijos #"+item["tag"]))
    descriptions = DESCRIPTIONS[mode]
    opening = descriptions[(item["number"] // 3) % len(descriptions)]
    if item["number"] == 1:
        opening = "Una figura está girada. ¿Cuántos segundos tardas en verla?"
    invitation = INVITATIONS[(item["number"] - 1) % len(INVITATIONS)]
    if not item.get("show_solution", True):
        invitation = "Deja tu respuesta en los comentarios."
    return "\n\n".join((opening, invitation, HASHTAGS[mode]))


def queue(channel, item, url, publish_at):
    caption = caption_for(item)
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
    print(f"{channel['service']} · Reto {item['number']:03d}: programado para {post['post']['dueAt']}.")


def reconcile(organization, channel, item, site, day, now, verify=False, dry_run=False):
    platform = channel["service"].lower()
    label = f"{platform} · Reto {item['number']:03d} ({day:%d/%m})"
    planned = datetime.combine(day, clock_time(POSTING_HOURS[platform][day.weekday()]), MADRID)
    url = urljoin(site.rstrip("/") + "/", item["video"])
    posts = matching_posts(organization, channel["id"], item, now, url)
    published = next((post for post in posts if is_published(post)), None)
    if published:
        check_publication(published, label)
        return
    if any(post["status"] == "sent" for post in posts):
        raise RuntimeError("Buffer lo marcó como enviado, pero no confirma publicación automática o manual.")
    sending = [post for post in posts if post["status"] == "sending"]
    if sending:
        if all(now - buffer_time(post.get("updatedAt"), planned) > timedelta(hours=1) for post in sending):
            raise RuntimeError("Buffer lleva más de una hora sin confirmar el envío.")
        print(f"{label}: Buffer está enviando el vídeo.")
        return
    pending = [post for post in posts if post["status"] == "scheduled"]
    scheduled = [buffer_time(post.get("dueAt"), planned) for post in pending
                 if buffer_time(post.get("dueAt"), planned) + PUBLISH_GRACE > now]
    if scheduled:
        due = min(scheduled).astimezone(MADRID)
        print(f"{label}: en cola de Buffer para el {due:%d/%m a las %H:%M} (Madrid).")
        return
    if len(posts) > 1:
        raise RuntimeError("Hay varias entradas pendientes o fallidas para este reto en el canal.")
    if posts and posts[0]["status"] in ("draft", "needs_approval"):
        raise RuntimeError("El vídeo está como borrador o pendiente de aprobación en Buffer.")

    if not verify and not posts and planned > now + timedelta(minutes=5):
        check_video(url)
        queue(channel, item, url, iso(planned))
        return
    if not verify or now < planned + PUBLISH_GRACE:
        print(f"{label}: publicación prevista a las {planned:%H:%M}. Se comprobará después de la franja.")
        return
    if now - planned >= RECOVERY_WINDOW:
        raise RuntimeError("Buffer no confirma la publicación tras 24 horas de seguimiento.")
    if dry_run:
        print(f"{label}: falta confirmación. La siguiente revisión activa recuperará esta publicación.")
        return
    if posts:
        post = posts[0]
        if post.get("schedulingType") == "notification":
            raise RuntimeError("Buffer configuró la publicación como recordatorio manual.")
        if post["status"] == "error" and now - buffer_time(post.get("updatedAt"), planned) < RETRY_COOLDOWN:
            print(f"{label}: Buffer devolvió un error reciente. Se revisará en el siguiente turno.")
            return
        problem = (post.get("error") or {}).get("message")
        if problem:
            print(f"{label}: Buffer informó de este fallo: {problem}")
        check_video(url)
        publish_existing(post["id"], label)
    else:
        # Si faltó la programación original, se verifica el MP4 y se crea una sola entrada.
        check_video(url)
        queue(channel, item, url, iso(now + timedelta(minutes=6)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--list-channels", action="store_true")
    parser.add_argument("--site")
    parser.add_argument("--date", type=date.fromisoformat)
    parser.add_argument("--verify", action="store_true", help="Comprueba los retos de hoy y ayer y recupera los pendientes.")
    parser.add_argument("--dry-run", action="store_true", help="Consulta Buffer sin hacer envíos.")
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
    if not args.site or (not args.verify and not args.date) or (args.dry_run and not args.verify):
        parser.error("Indica --site y --date para programar, o --site y --verify para comprobar.")
    now = datetime.now(MADRID)
    if args.verify:
        from reto import challenge

        days = (now.date() - timedelta(days=1), now.date())
        items = []
        for day in days:
            item = challenge(day)
            items.append((day, item | {"video": f"./videos/reto-{day}.mp4", "narrated": bool(item.get("voice"))}))
    else:
        item = json.loads(Path("dist/reto.json").read_text(encoding="utf-8"))
        if item["date"] != args.date.isoformat():
            raise SystemExit("La fecha solicitada no coincide con el reto generado.")
        if args.date not in (now.date(), now.date() + timedelta(days=1)):
            raise SystemExit("Solo se programa automáticamente el reto de hoy o de mañana (hora de Madrid).")
        items = [(args.date, item)]
    targets = destinations(organization)
    failures = []
    for platform, matches in targets.items():
        if len(matches) != 1:
            failures.append(f"{platform}: Buffer debe identificar un solo canal de @pillaloen30.")
            continue
        org_id, target = matches[0]
        for day, item in items:
            try:
                reconcile(org_id, target, item, args.site, day, now, args.verify, args.dry_run)
            except RuntimeError as error:
                failures.append(f"{platform} · {day:%d/%m}: {error}")

    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
