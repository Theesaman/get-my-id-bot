"""Kichik veb-server: Render kabi hostinglar uchun.

Render bepul "Web Service" port ochishni talab qiladi va 15 daqiqa murojaat
bo'lmasa uxlab qoladi. cron-job.org har 5 daqiqada /health ga murojaat qilib,
botni uyg'oq ushlaydi. PORT o'zgaruvchisi bo'lmasa (kompyuterda), server ishga tushmaydi.
"""

import logging
import os
import time

from aiohttp import web

log = logging.getLogger(__name__)
STARTED = time.time()


async def health(_: web.Request) -> web.Response:
    return web.Response(text=f"ok, uptime {int(time.time() - STARTED)}s")


async def start_web_server() -> web.AppRunner | None:
    port = os.getenv("PORT")
    if not port:
        return None
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(port)).start()
    log.info("Veb-server ishga tushdi: port %s (/health)", port)
    return runner
