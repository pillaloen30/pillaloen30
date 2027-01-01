"""Modo manual de mantenimiento. Actualiza el reto y la descripción de las entradas pendientes."""

from datetime import datetime, date, timedelta
from hashlib import sha256
import json
import os
import time
from urllib.request import urlopen
from urllib.parse import urljoin

import buffer_post as buffer
from reto import challenge, public_item
from relatos import VERSION

FIELDS = "id text status schedulingType dueAt externalLink assets { type source }"


def get_post(pid):
    query = "query { post(input: {id: %s}) { %s } }" % (json.dumps(pid), FIELDS)
    return buffer.api(query)["post"]


def eligible(before, prefix, now, clean=None, asset=None):
    return (
        before
        and before["status"] == "scheduled"
        and not before.get("externalLink")
        and before.get("schedulingType") == "automatic"
        and ((before.get("text") or "").startswith(prefix)
             or clean is not None and before.get("text") == clean and
             len(before.get("assets") or []) == 1 and buffer.matches_video_source(before["assets"][0].get("source"), asset))
        and before.get("dueAt")
        and datetime.fromisoformat(before["dueAt"]) > now + timedelta(minutes=5)
        and len(before.get("assets") or []) == 1
        and before["assets"][0]["type"].lower() == "video"
    )


def replace(before, url, caption=None):
    # El horario y el canal son inmutables. Si cambia el juego, cambia su descripción.
    text = "" if caption is None else "text: " + json.dumps(caption, ensure_ascii=False) + ", "
    expected = before if caption is None else before | {"text": caption}
    result = buffer.api("""mutation {
      editPost(input: {id: %s, %sassets: [{video: {url: %s, metadata: {thumbnailOffset: 1000}}}]}) {
        ... on PostActionSuccess { post { id } }
        ... on MutationError { message }
      }
    }""" % (json.dumps(before["id"]), text, json.dumps(url)))["editPost"]
    if (result.get("post") or {}).get("id") != before["id"]:
        raise RuntimeError(result.get("message") or "Buffer no confirmó la edición.")
    for i in range(5):
        if i:
            time.sleep(8)
        updated = get_post(before["id"])
        if not updated or any(
            updated[k] != expected[k] for k in ("id", "status", "text", "dueAt", "schedulingType")
        ):
            raise RuntimeError("Revisar el estado y horario de la entrada editada.")
        assets = updated.get("assets") or []
        if (
            len(assets) == 1
            and assets[0]["type"].lower() == "video"
            and assets[0].get("source")
            and assets[0]["source"] != before["assets"][0]["source"]
        ):
            return
    raise RuntimeError("Edición aceptada. No se pudo confirmar el cambio del vídeo en Buffer.")


def verify_file(url, digest):
    for attempt in range(8):
        if attempt:
            time.sleep(9)
        try:
            with urlopen(url, timeout=30) as r:
                if (
                    r.headers.get_content_type() == "video/mp4"
                    and sha256(r.read(32 * 1024 * 1024)).hexdigest() == digest
                ):
                    return
        except OSError:
            pass
    raise RuntimeError("El MP4 publicado no coincide con la versión A2. Se conserva la cola.")


def refresh(org, channel, item, digest, site):
    now = datetime.now(buffer.MADRID)
    day = date.fromisoformat(item["date"])
    expected = public_item(challenge(day))
    if (
        item.get("voice_version") != VERSION
        or not item.get("narrated")
        or any(item.get(k) != v for k, v in expected.items())
        or item["video"] != f"./videos/reto-{day}.mp4"
        or len(digest) != 64
    ):
        raise RuntimeError("El fichero y la ficha de A2 no coinciden con el reto.")
    url = urljoin(site.rstrip("/") + "/", item["video"]) + "?voz=" + VERSION + "-" + digest[:16]
    prefix = f"Reto {item['number']:03d} | "
    clean = buffer.caption_for(item)
    label = f"{channel['service']} · {day}"
    posts = buffer.matching_posts(org, channel["id"], item, now, url)
    if posts and all(buffer.is_published(p) or p["status"] == "sent" for p in posts):
        print(f"{label}: ya enviada. No se toca.")
        return
    if not posts:
        print(f"{label}: sin entrada pendiente. Sin cambios.")
        return
    if len(posts) != 1 or posts[0]["status"] != "scheduled":
        raise RuntimeError("Hay otra entrada o el estado no permite editar.")
    pid = posts[0]["id"]
    before = get_post(pid)
    if not eligible(before, prefix, now, clean, url):
        raise RuntimeError("El envío no está pendiente, es inminente o su contenido es distinto.")
    due = datetime.fromisoformat(before["dueAt"]).astimezone(buffer.MADRID)
    if due.date() != day:
        raise RuntimeError("La fecha del reto no coincide con la de la cola.")
    if before["assets"][0]["source"] == url and before["text"] == buffer.caption_for(item):
        print(f"{label}: ya usa A2 para las {due:%H:%M} de Madrid.")
        return
    verify_file(url, digest)
    if get_post(pid) != before or not eligible(before, prefix, datetime.now(buffer.MADRID), clean, url):
        raise RuntimeError("La entrada cambió durante la comprobación. Sin cambios.")
    replace(before, url, buffer.caption_for(item))
    print(
        f"{label}: reto y descripción actualizados y verificados. Misma entrada y hora {due:%H:%M} de Madrid."
    )


if __name__ == "__main__":
    destinations = buffer.destinations(os.getenv("BUFFER_ORGANIZATION"))
    errors = []
    for key in ["NEXT_CHALLENGE", "CHALLENGE"]:
        data = json.loads(os.environ[key])
        for network, targets in destinations.items():
            try:
                if len(targets) != 1:
                    raise RuntimeError("Canal no identificado de forma unívoca.")
                org, target = targets[0]
                refresh(org, target, data, os.environ[key + "_SHA"], os.environ["SITE_URL"])
            except (RuntimeError, ValueError, KeyError) as error:
                errors.append(f"{network} {data['date']}: {error}")
    if errors:
        raise SystemExit("\n".join(errors))
