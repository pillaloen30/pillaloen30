# Píllalo en 30

Desde el **3 de enero de 2027** el reto diario es siempre extremo. La fecha de corte preserva los vídeos, textos y enlaces ya programados para el 1 y el 2 de enero. El flujo sigue generando hoy y mañana con el mismo formato de archivos, locuciones A2 y 30 segundos completos de juego. Todos los vídeos cierran con «Déjalo en los comentarios» en voz y en pantalla. El vídeo y la descripción nunca dan la solución. La web indica si se ha acertado sin enseñar la respuesta ni el razonamiento.

`extremo.py` alterna diez formatos en bloques de diez días. La fila de cine necesita las seis relaciones de las tres entradas. La caja exige cinco pistas sobre 30.240 claves sin repeticiones. Las declaraciones cruzadas y las cuentas se comprueban por enumeración. Las rutas comparan el gasto con y sin giros, y el puente exige que influyan las dos prohibiciones. Las fichas se resuelven contra un adversario óptimo. Las urnas combinan dos probabilidades condicionales mediante la probabilidad total. El dado y los mapas tienen tres alternativas que fallan por una única orientación. `cartel.py` dibuja el mismo tablero para el vídeo y el juego. La verificación de Buffer solo importa lógica de la biblioteca estándar.

Para generar una muestra sin publicarla, ejecuta `python reto.py --date 2027-01-03 --preview`. Para probar el calendario, el montaje y la identificación de las entradas de Buffer, ejecuta `python -m unittest test_voz_a2 test_buffer_caption`. No cambies las semillas de fechas ya programadas.

### Archivo

El catálogo anterior, usado del 13 de diciembre de 2026 al 2 de enero de 2027, tiene veinte juegos distintos por bloque. Hay casos de detectives, constelaciones, rutas de coste mínimo, lógica de declaraciones, probabilidad condicionada, juegos de palabras, memoria y estrategia. Cada bloque incluye dos retos fáciles, cinco medios, nueve difíciles y cuatro muy difíciles. Al volver a generar estos vídeos se aplica el mismo cierre sin soluciones.

La voz masculina **A2 Continua** presenta el problema. A continuación hay 30 segundos completos para resolverlo y un cierre que invita a comentar y seguir la cuenta. Las locuciones se generaron con Qwen3-TTS y una referencia sintética propia. `relatos.zip` incluye 21 presentaciones, cuatro cierres y su índice con guiones y huellas SHA-256. El montaje diario no descarga modelos ni requiere una API de pago. Cada nuevo guion requiere grabar y validar su locución. Para reproducir las fechas anteriores se conservan el generador y el banco de audio anteriores.

`casos.py` reconstruye el historial a partir de las fechas y las semillas fijas. Conserva el orden del catálogo y usa otra fecha de inicio para futuras versiones. `escenas.py` dibuja el tablero, `relatos.py` monta el vídeo y `web_reto.py` adapta el juego a la web. Ejecuta `python -m unittest test_voz_a2` para comprobar los primeros 400 tableros, las pistas, la sincronización y la edición simulada de la cola.

Créditos de las locuciones y su referencia sintética, con ajustes propios de pronunciación, prosodia y mezcla. Qwen3-TTS VoiceDesign y Base, Pocket TTS y [adaptación castellana de inferencekey](https://huggingface.co/inferencekey/pocket-tts-spanish-24l-castilian) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), Piper es_ES-sharvard y [datos Sharvard](https://datashare.ed.ac.uk/handle/10283/574) ([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)).

## Identidad

- Nombre visible en las dos redes. **Píllalo en 30**
- Usuario propuesto. **@pillaloen30**. Si ya está ocupado, prueba **@pillalo.en30** en las dos redes.
- Bio para Instagram. **¿Lo pillas en 30 segundos? ⚡ Un reto visual al día. Comenta tu tiempo ↓**
- Bio para TikTok. **Un reto visual al día ⚡ ¿Lo pillas en 30 segundos?**
- Avatar. Abre `site/avatar.svg`. En el paquete también se incluye en PNG para subirlo directamente.

## Abrir las cuentas

1. Crea un correo dedicado al proyecto. Usa el gestor de contraseñas del sistema para el correo y cada servicio. Guarda también los códigos de recuperación en el gestor.
2. Crea el perfil de [Instagram](https://www.instagram.com/accounts/emailsignup/) y cámbialo a **Profesional → Creador** desde la configuración. Crea también el perfil de [TikTok](https://www.tiktok.com/signup). Conecta cada uno desde [Buffer](https://buffer.com/) iniciando sesión en la propia red.
3. Crea una [organización gratuita de GitHub](https://github.com/organizations/plan) desde tu cuenta personal si quieres que la marca tenga un espacio propio. Crea allí un repositorio público nuevo, `pillaloen30`. GitHub permite una sola cuenta personal gratuita por persona. También puedes usar un repositorio público en tu cuenta actual.

## Hacer funcionar la web

1. Sube los archivos del proyecto a la rama principal del repositorio. Incluye el directorio `.github/workflows`.
2. En el repositorio abre **Settings → Pages** y elige **GitHub Actions** como fuente. En **Actions → Reto diario → Run workflow**, deja desactivada la publicación en redes para la primera prueba.
3. Abre el enlace de `github-pages` que aparece en la ejecución. Comprueba el juego y el vídeo. La tarea diaria se inicia a las 04:23 en España peninsular para tener lista incluso la publicación más temprana. GitHub puede retrasar una ejecución programada y pausa la programación si el repositorio público pasa 60 días sin actividad.

Para probar un reto futuro, indica `preview_date` al ejecutar el flujo manualmente. El MP4 aparece como artefacto descargable de esa ejecución.

## Activar la programación de redes

1. En [Buffer](https://buffer.com/) confirma que el perfil de Instagram Creador y el de TikTok publican automáticamente con MP4. Usa el plan gratuito, que admite hasta tres canales y diez publicaciones en cola por canal.
2. Genera una clave personal de la [API de Buffer](https://publish.buffer.com/settings/api) en su apartado de configuración. Guárdala como **secreto** de GitHub Actions con el nombre `BUFFER_API_KEY` desde **Settings → Secrets and variables → Actions**. El token vive en ese secreto. El repositorio contiene únicamente el nombre de la variable.
3. El generador identifica los perfiles `@pillaloen30` de Instagram y TikTok en Buffer. Si cambias sus nombres, puedes fijar sus identificadores mediante `BUFFER_ORGANIZATION`, `BUFFER_INSTAGRAM_CHANNEL` y `BUFFER_TIKTOK_CHANNEL` en las variables de Actions. El comando `python buffer_post.py --list-channels` permite consultar los identificadores usando la clave como variable de entorno.
4. Después de ver el vídeo piloto, crea la variable `AUTO_PUBLICAR` con el valor `true`. En una prueba manual marca también **Programar también el vídeo en Instagram y TikTok**. Comprueba las dos colas en Buffer.
5. El generador programa una publicación diaria por canal, según la tabla. GitHub Actions comprueba Instagram y TikTok por separado a los minutos 20 y 50 de las franjas de publicación y de otras horas de seguimiento. Después de 15 minutos de margen, vuelve a enviar la misma entrada fallida de Buffer o programa el MP4 si falta la entrada. Espera al menos 30 minutos tras un fallo antes de reintentar y registra un error si sigue pendiente tras 24 horas. En una ejecución manual, `verify_social=inspect` consulta el estado y `verify_social=recover` también recupera los pendientes. El sitio conserva los vídeos de siete días anteriores y `AUTO_PUBLICAR=false` pausa la programación y los reintentos.

| Día (hora peninsular) | Instagram Reels | TikTok |
| --- | ---: | ---: |
| Lunes | 19:00 | 13:00 |
| Martes | 19:00 | 20:00 |
| Miércoles | 18:00 | 21:00 |
| Jueves | 20:00 | 13:00 |
| Viernes | 22:00 | 18:00 |
| Sábado | 21:00 | 17:00 |
| Domingo | 21:00 | 09:00 |

Los horarios son una hipótesis inicial para España basada en los estudios de [Instagram](https://buffer.com/resources/when-is-the-best-time-to-post-on-instagram/) y [TikTok](https://buffer.com/resources/best-time-to-post-on-tiktok/) de Buffer y en la [franja de visualizaciones de TikTok](https://metricool.com/wp-content/uploads/tiktok-study-2026-ES.pdf) de Metricool. Tras cuatro semanas, compara vistas y, si están disponibles, el porcentaje de reproducciones completas y las veces que se comparte cada vídeo. Compara por red y por tipo de reto a la misma edad de publicación. Ajusta la tabla `POSTING_HOURS` en `buffer_post.py` cuando tengas resultados de tus propios perfiles.

## Ejecutar en local

Requisitos. Python 3.12 o compatible, FFmpeg y las fuentes DejaVu Sans. En Linux se pueden instalar con el paquete `fonts-dejavu-core`. Si usas Windows, instala FFmpeg y las fuentes e indica su carpeta mediante `RETO_FONT_DIR`.

```shell
python -m pip install -r requirements.txt
python reto.py --date 2026-12-13 --preview
python -m http.server 8080 --directory dist
```

Abre [localhost:8080](http://localhost:8080) para jugar. El MP4, la imagen opcional y la web quedan en `dist/`. Generar el contenido no llama a ninguna API de IA. Puedes cambiar la fecha para ver otros retos.

## Renovar un reto en espera

En Reto diario, el modo manual `verify_social=voz_a2`, sin fecha de vista previa, genera los MP4 de hoy y mañana. Antes de editar comprueba la huella SHA-256 de cada vídeo servido por Pages. En los dos canales configurados sustituye el vídeo y su descripción solo si el reto automático sigue programado. Comprueba después el identificador, la fecha, el estado, el texto y el cambio del archivo. Omite las publicaciones enviadas y los huecos sin entrada. Ante un duplicado o un envío inminente no modifica esa entrada. Esta operación no crea publicaciones ni cambia las horas.
